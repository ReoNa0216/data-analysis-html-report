#!/usr/bin/env python3
"""Automated QA auditor for self-contained data-analysis HTML reports (v1.5)."""
import argparse
import base64
import json
import re
import struct
import sys
from html.parser import HTMLParser
from pathlib import Path


BANNED_SHORTHAND_PATTERNS = (
    "硬删", "硬切", "套死", "拉偏", "锐减", "拆解", "洗掉", "落盘", "盲飞",
    "各自建标", "有效降污", "高尾区", "单步排除", "去双", "排双",
)
OPTION_CODE = re.compile(
    r"((?:方案|(?<![A-Za-z0-9_])(?i:scheme)) *[A-Z](?![A-Za-z0-9_]))"
    r"(?: *[（(]([^（）()\n]*)[）)])?"
)
# ASCII boundaries also catch identifiers directly adjacent to Chinese prose.
CODE_IDENTIFIER = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b", re.ASCII)
URL_OR_DOI = re.compile(
    r"(?:[a-z][a-z0-9+.-]*://|(?:[a-z0-9-]+\.)+[a-z]{2,}(?::[0-9]+)?[/?#]|10\.[0-9]{4,9}/)"
    r"[^\s<>\"'，。；：、！？（）【】]+",
    re.IGNORECASE,
)
HIDDEN_STYLE = re.compile(r"(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\b", re.IGNORECASE)
BLOCK_TAGS = {
    "p", "li", "div", "section", "article", "header", "footer", "aside", "nav",
    "h1", "h2", "h3", "h4", "h5", "h6", "br", "hr", "th", "td", "caption",
    "figure", "figcaption", "pre", "dt", "dd", "blockquote",
}
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
    "param", "source", "track", "wbr",
}
NON_PROSE_TAGS = {"pre", "code", "a"}


def parse_png_metadata(png_bytes: bytes) -> dict:
    """Read IHDR dimensions and optional tEXt/pHYs metadata from PNG bytes."""
    info = {"width": 0, "height": 0, "dpi": 300.0, "text": {}}
    if len(png_bytes) < 24 or png_bytes[:8] != b"\x89PNG\r\n\x1a\n":
        return info
    pos = 8
    while pos + 8 <= len(png_bytes):
        length, ctype = struct.unpack(">I4s", png_bytes[pos : pos + 8])
        data = png_bytes[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR" and len(data) >= 8:
            info["width"], info["height"] = struct.unpack(">II", data[:8])
        elif ctype == b"pHYs" and len(data) >= 9:
            ppux, _ppuy, unit = struct.unpack(">IIB", data[:9])
            if unit == 1 and ppux > 0:
                info["dpi"] = round(ppux / 39.3700787, 1)
        elif ctype == b"tEXt" and b"\x00" in data:
            k, v = data.split(b"\x00", 1)
            info["text"][k.decode("latin1", errors="ignore")] = v.decode("utf-8", errors="ignore")
        elif ctype == b"IEND":
            break
    return info


class ReportStructureParser(HTMLParser):
    """Extract visible text, <p>/<li> lengths, section/formula counts, KPIs, and figure guides."""

    def __init__(self):
        super().__init__()
        self._skip_tags = []
        self._non_prose_depth = 0
        self._block_stack = []
        self._current_buf = []
        self.blocks = []
        self.all_visible_text = []
        self.prose_text = []

        self.card_sections = []
        self.eq_displays = 0

        # Track KPI cards
        self._kpi_depth = 0
        self._cur_kpi = None
        self._kpi_part = None
        self.kpis = []

        # Track fig-block -> fig-guide -> guide-box nesting
        self._fig_depth = 0
        self._cur_fig = None
        self._guide_depth = 0
        self.figures = []

    def _text_boundary(self):
        # Separate adjacent cells/blocks while preserving words split by inline markup.
        self.all_visible_text.append("\n")
        self.prose_text.append("\n")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if (self._skip_tags or tag in ("style", "script", "template", "title")
                or "hidden" in attrs or HIDDEN_STYLE.search(attrs.get("style") or "")):
            if tag not in VOID_TAGS:
                self._skip_tags.append(tag)
            return
        if tag in BLOCK_TAGS:
            self._text_boundary()
        if tag in VOID_TAGS:
            return
        if tag in NON_PROSE_TAGS:
            self._non_prose_depth += 1
            self.prose_text.append(" ")

        cls = (attrs.get("class") or "").split()
        if tag == "section" and "card" in cls:
            self.card_sections.append(attrs.get("id") or f"card_{len(self.card_sections)+1}")
        if "eq-display" in cls:
            self.eq_displays += 1

        if tag in ("p", "li"):
            self._block_stack.append(tag)
            self._current_buf.append([])

        # KPI tracking
        if self._kpi_depth > 0:
            self._kpi_depth += 1
            for part in ("label", "val", "sub"):
                if part in cls:
                    self._kpi_part = part
        elif "kpi" in cls:
            self._kpi_depth = 1
            self._cur_kpi = {"label": [], "val": [], "sub": []}
            self._kpi_part = None

        # Figure & 4-part guide tracking
        if self._fig_depth > 0:
            self._fig_depth += 1
            if "fig-guide" in cls:
                self._cur_fig["guides"] += 1
                self._guide_depth = 1
            elif self._guide_depth > 0:
                self._guide_depth += 1
                if "guide-box" in cls:
                    self._cur_fig["guide_boxes"] += 1
        elif "fig-block" in cls:
            self._fig_depth = 1
            self._cur_fig = {"id": attrs.get("id") or f"fig_{len(self.figures)+1}", "guides": 0, "guide_boxes": 0}

    def handle_endtag(self, tag):
        if self._skip_tags:
            if tag == self._skip_tags[-1]:
                self._skip_tags.pop()
            return
        if tag in VOID_TAGS:
            return
        if tag in BLOCK_TAGS:
            self._text_boundary()
        if tag in NON_PROSE_TAGS and self._non_prose_depth:
            self._non_prose_depth -= 1

        if tag in ("p", "li") and self._block_stack:
            opened = self._block_stack.pop()
            text = re.sub(r"\s+", " ", "".join(self._current_buf.pop())).strip()
            if text:
                self.blocks.append((opened, text))

        if self._kpi_depth > 0:
            self._kpi_depth -= 1
            if self._kpi_depth == 1:
                self._kpi_part = None
            elif self._kpi_depth == 0 and self._cur_kpi is not None:
                self.kpis.append({k: re.sub(r"\s+", " ", "".join(v)).strip() for k, v in self._cur_kpi.items()})
                self._cur_kpi = None

        if self._fig_depth > 0:
            if self._guide_depth > 0:
                self._guide_depth -= 1
            self._fig_depth -= 1
            if self._fig_depth == 0 and self._cur_fig is not None:
                self.figures.append(self._cur_fig)
                self._cur_fig = None

    def handle_data(self, data):
        if self._skip_tags:
            return
        self.all_visible_text.append(re.sub(r"\s+", " ", data))
        if not self._non_prose_depth:
            self.prose_text.append(data)
        if self._current_buf:
            self._current_buf[-1].append(data)
        if self._cur_kpi is not None and self._kpi_part is not None:
            self._cur_kpi[self._kpi_part].append(data)


def audit_html(
    html_path: Path, max_block_chars: int = 180, target_web_px: int = 980, skip_dir_check: bool = False
) -> dict:
    raw = html_path.read_text(encoding="utf-8")
    parser = ReportStructureParser()
    parser.feed(raw)
    parser.close()
    visible = "".join(parser.all_visible_text)

    checks = []
    fails = 0
    warns = 0

    def record(name, status, detail):
        nonlocal fails, warns
        checks.append({"check": name, "status": status, "detail": detail})
        if status == "FAIL":
            fails += 1
        elif status == "WARN":
            warns += 1

    # 1. Zero middle-dot U+00B7 in visible text
    mid_dots = visible.count("\u00b7")
    record(
        "zero_middle_dot",
        "PASS" if mid_dots == 0 else "FAIL",
        f"Found {mid_dots} middle-dot (U+00B7) characters in visible text.",
    )

    # 2. SimSun font-face covering Chinese curly quotes (U+201C-201D) and CJK
    has_simsun_quotes = bool(
        re.search(r"@font-face[\s\S]*?SimSun[\s\S]*?U\+201C-201D", raw, re.IGNORECASE)
        or re.search(r"@font-face[\s\S]*?U\+201C-201D[\s\S]*?SimSun", raw, re.IGNORECASE)
    )
    record(
        "simsun_cjk_and_quotes",
        "PASS" if has_simsun_quotes else "FAIL",
        "Verified @font-face mapping SimSun to CJK and curly quotes (U+201C-201D)."
        if has_simsun_quotes
        else "Missing @font-face rule mapping SimSun to U+201C-201D curly quotes.",
    )

    # 3. Times New Roman present for English/Latin
    has_tnr = "Times New Roman" in raw
    record(
        "times_new_roman_latin",
        "PASS" if has_tnr else "FAIL",
        "Times New Roman font declaration present." if has_tnr else "Missing Times New Roman font declaration.",
    )

    # 4. Unified equation font styling & formula count
    math_blocks = re.findall(r"<math\b", raw)
    if math_blocks:
        record(
            "math_font_unified",
            "FAIL",
            f"Found {len(math_blocks)} raw <math> block(s); use pure CSS .eq-display instead.",
        )
    elif parser.eq_displays > 0:
        has_eq_css = ".eq-display" in raw and ".eq-var" in raw
        status = "FAIL" if not has_eq_css else ("WARN" if parser.eq_displays > 3 else "PASS")
        record(
            "math_font_unified",
            status,
            f"Found {parser.eq_displays} pure CSS .eq-display formula(s) (recommended <= 3).",
        )
    else:
        record("math_font_unified", "PASS", "No formula blocks present.")

    # 5. Section architecture check (canonical 5 main sections)
    n_sec = len(parser.card_sections)
    record(
        "five_section_architecture",
        "PASS" if n_sec == 5 else "WARN",
        f"Detected {n_sec} main <section class='card'> block(s): {parser.card_sections} (canonical = 5).",
    )

    # 6. Embedded base64 images integrity + PNG pixel width & 980 px font legibility audit
    b64_matches = list(re.finditer(r'src="data:image/(png|svg\+xml|jpeg);base64,([A-Za-z0-9+/=]+)"', raw))
    external_imgs = re.findall(r'<img\b[^>]*\bsrc="(?!data:image/|")([^"]+)"', raw)
    if external_imgs:
        record("self_contained_images", "FAIL", f"Found {len(external_imgs)} external <img> src(s).")
    else:
        record(
            "self_contained_images",
            "PASS" if b64_matches else "WARN",
            f"All {len(b64_matches)} embedded image(s) are self-contained base64.",
        )

    png_notes = []
    png_warn = False
    for idx, m in enumerate(b64_matches, 1):
        if m.group(1) != "png":
            continue
        meta = parse_png_metadata(base64.b64decode(m.group(2)))
        w, h, dpi = meta["width"], meta["height"], meta["dpi"]
        min_pt_raw = meta["text"].get("min_font_pt")
        equiv_str = ""
        if min_pt_raw:
            try:
                min_pt = float(min_pt_raw)
                eq_px = min_pt * (dpi / 72.0) * (target_web_px / max(w, 1))
                equiv_str = f", min_pt={min_pt:.1f} -> {eq_px:.1f}px@{target_web_px}px"
                if eq_px < 12.5:
                    png_warn = True
            except ValueError:
                pass
        if w > 4000:
            png_warn = True
        png_notes.append(f"Fig{idx}:{w}x{h}@{dpi:.0f}dpi{equiv_str}")
    if png_notes:
        record(
            "figure_web_legibility",
            "WARN" if png_warn else "PASS",
            "; ".join(png_notes) + (" [WARN: width > 4000 px or equiv font < 12.5 px]" if png_warn else ""),
        )

    # 7. Unrendered template braces
    unrendered = len(re.findall(r"\{\{|\}\}", raw))
    record(
        "no_unrendered_braces",
        "PASS" if unrendered == 0 else "FAIL",
        f"Unrendered template braces found: {unrendered}.",
    )

    # 8. Anti-wall-of-text length check
    long_blocks = [(tag, len(txt), txt[:55] + "...") for tag, txt in parser.blocks if len(txt) > max_block_chars]
    record(
        "anti_wall_of_text",
        "PASS" if not long_blocks else "WARN",
        f"{len(long_blocks)} block(s) exceed {max_block_chars} chars"
        + (f": {long_blocks[:3]}" if long_blocks else "."),
    )

    # 9. KPI card completeness & plain-language screen
    if parser.kpis:
        incomplete_kpis = [k for k in parser.kpis if not (k["label"] and k["val"] and k["sub"])]
        record(
            "kpi_structure",
            "PASS" if not incomplete_kpis else "WARN",
            f"Checked {len(parser.kpis)} KPI card(s); incomplete={len(incomplete_kpis)}.",
        )

    # 10. Cross-domain language checks
    hits = [term for term in BANNED_SHORTHAND_PATTERNS if term in visible]
    record(
        "plain_language_gate",
        "PASS" if not hits else "WARN",
        f"Flagged phrase(s) present: {hits}" if hits else "No flagged shorthand detected.",
    )
    # An adjacent parenthesis can define the option. A preference alone cannot.
    codes = sorted({
        code for code, label in OPTION_CODE.findall(visible)
        if label.strip().casefold() in {"", "推荐", "备选", "recommended", "alternative"}
    })
    record(
        "no_bare_option_codes",
        "WARN" if codes else "PASS",
        f"Check for same-screen definitions of {codes}." if codes else "No bare option codes detected.",
    )
    prose = URL_OR_DOI.sub(" ", "".join(parser.prose_text))
    fields = sorted({word for word in CODE_IDENTIFIER.findall(prose) if len(word) >= 6})
    record(
        "no_leaked_code_identifiers",
        "WARN" if fields else "PASS",
        f"Possible internal fields in prose or tables: {fields}." if fields else "No internal field names detected.",
    )

    # 11. Structured 4-part figure reading guide check (exactly 1 guide & 4 guide-boxes per fig-block)
    if parser.figures:
        bad_figs = [f for f in parser.figures if f["guides"] != 1 or f["guide_boxes"] != 4]
        record(
            "structured_figure_guides",
            "PASS" if not bad_figs else "FAIL",
            f"Figures={len(parser.figures)}; every figure has 1 .fig-guide with 4 .guide-box panels."
            if not bad_figs
            else f"Figures failing 4-part guide check: {bad_figs}",
        )

    # 12. Only inspect the report's immediate siblings, never the build tree.
    if not skip_dir_check:
        artifacts = sorted(
            item.name for item in html_path.parent.iterdir()
            if (item.name.lower() in {"figures", "figs", "images"} and item.is_dir())
            or (item.suffix.lower() in {".png", ".pdf", ".svg"} and item.is_file())
        )
        record(
            "clean_delivery_directory",
            "WARN" if artifacts else "PASS",
            f"Move figure artifacts to a separate build directory: {artifacts}."
            if artifacts else "No figure directories or loose PNG/PDF/SVG files found.",
        )

    verdict = "FAIL" if fails > 0 else ("WARN" if warns > 0 else "PASS")
    return {
        "file": str(html_path),
        "bytes": html_path.stat().st_size,
        "verdict": verdict,
        "fails": fails,
        "warns": warns,
        "checks": checks,
        "manual_visual_checklist": [
            "Open rendered desktop (1440x900) and mobile (390x844) screenshots at 100% zoom and confirm zero horizontal overflow.",
            "Verify KPI cards, Section 2 glossary, and every figure are legible without zooming (no faint gray text, no text-wall slides).",
            "Confirm a reader can tell at a glance: what is tested, how it is judged, and how long each option takes.",
        ],
    }


def main():
    ap = argparse.ArgumentParser(description="Audit a data-analysis HTML report against skill v1.5 rules.")
    ap.add_argument("html_file", type=Path, help="Path to the HTML report file")
    ap.add_argument("--max-block-chars", type=int, default=180, help="Character threshold for wall-of-text warning")
    ap.add_argument("--target-web-px", type=int, default=980, help="Expected desktop figure container width in px")
    ap.add_argument("--skip-dir-check", action="store_true", help="Skip the report directory check")
    ap.add_argument("--json", action="store_true", help="Print JSON summary")
    args = ap.parse_args()

    result = audit_html(
        args.html_file, max_block_chars=args.max_block_chars, target_web_px=args.target_web_px,
        skip_dir_check=args.skip_dir_check,
    )
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"HTML Report Audit (v1.5): {result['verdict']} ({result['bytes']:,} bytes) — {result['file']}")
        for c in result["checks"]:
            print(f"  [{c['status']:4s}] {c['check']}: {c['detail']}")
        print("  [NOTE] Manual visual checklist:")
        for item in result["manual_visual_checklist"]:
            print(f"         - {item}")
    sys.exit(1 if result["fails"] > 0 else 0)


if __name__ == "__main__":
    main()
