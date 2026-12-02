#!/usr/bin/env python3
"""Automated QA auditor for self-contained data-analysis HTML reports (v1.4)."""
import argparse
import base64
import json
import re
import struct
import sys
from html.parser import HTMLParser
from pathlib import Path


BANNED_SHORTHAND_PATTERNS = [
    ("人时", r"人时"),
    ("机时", r"机时(?!间)"),
    ("综合 h", r"综合\s*h"),
    ("3 码分池", r"3\s*码分池"),
    ("5 池 20 轮即具高收益", r"5\s*池\s*20\s*轮即具高收益"),
    ("排程", r"排程"),
    ("台架", r"台架"),
    ("短区组", r"短区组"),
    ("短峰", r"短峰"),
    ("尾峰", r"尾峰"),
    ("光码", r"光码"),
    ("质谱码", r"质谱码"),
    ("盲飞", r"盲飞"),
    ("找峰窗口", r"找峰窗口"),
    ("落盘", r"落盘"),
    ("不能直接等同活细胞通量", r"不能直接等同活细胞通量"),
]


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
        self._skip_depth = 0
        self._block_stack = []
        self._current_buf = []
        self.blocks = []
        self.all_visible_text = []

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

    def _classes(self, attrs) -> set:
        for k, v in attrs:
            if k == "class" and v:
                return set(v.split())
        return set()

    def _attr(self, attrs, name: str):
        for k, v in attrs:
            if k == name:
                return v
        return None

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script"):
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return

        cls = self._classes(attrs)
        if tag == "section" and "card" in cls:
            self.card_sections.append(self._attr(attrs, "id") or f"card_{len(self.card_sections)+1}")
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
            self._cur_fig = {"id": self._attr(attrs, "id") or f"fig_{len(self.figures)+1}", "guides": 0, "guide_boxes": 0}

    def handle_endtag(self, tag):
        if tag in ("style", "script") and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if self._skip_depth > 0:
            return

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
        if self._skip_depth > 0:
            return
        self.all_visible_text.append(data)
        if self._current_buf:
            self._current_buf[-1].append(data)
        if self._cur_kpi is not None and self._kpi_part is not None:
            self._cur_kpi[self._kpi_part].append(data)


def audit_html(html_path: Path, max_block_chars: int = 180, target_web_px: int = 980) -> dict:
    raw = html_path.read_text(encoding="utf-8")
    parser = ReportStructureParser()
    parser.feed(raw)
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

    # 10. Compressed jargon & defensive phrasing screen
    hits = [label for label, pat in BANNED_SHORTHAND_PATTERNS if re.search(pat, visible)]
    record(
        "plain_language_gate",
        "PASS" if not hits else "WARN",
        "No flagged shorthand or defensive phrases detected."
        if not hits
        else f"Flagged phrase(s) present: {hits}",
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
    ap = argparse.ArgumentParser(description="Audit a data-analysis HTML report against skill v1.4 rules.")
    ap.add_argument("html_file", type=Path, help="Path to the HTML report file")
    ap.add_argument("--max-block-chars", type=int, default=180, help="Character threshold for wall-of-text warning")
    ap.add_argument("--target-web-px", type=int, default=980, help="Expected desktop figure container width in px")
    ap.add_argument("--json", action="store_true", help="Print JSON summary")
    args = ap.parse_args()

    result = audit_html(args.html_file, max_block_chars=args.max_block_chars, target_web_px=args.target_web_px)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"HTML Report Audit (v1.4): {result['verdict']} ({result['bytes']:,} bytes) — {result['file']}")
        for c in result["checks"]:
            print(f"  [{c['status']:4s}] {c['check']}: {c['detail']}")
        print("  [NOTE] Manual visual checklist:")
        for item in result["manual_visual_checklist"]:
            print(f"         - {item}")
    sys.exit(1 if result["fails"] > 0 else 0)


if __name__ == "__main__":
    main()
