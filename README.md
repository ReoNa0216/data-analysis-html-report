# data-analysis-html-report

Agent skill for designing, writing, revising, and auditing self-contained Chinese data-analysis and engineering-plan HTML reports for domain experts.

## Highlights

- **Typography & Math**: `SimSun` for Chinese prose/curly quotes + `Times New Roman` for Latin/numbers/equations; crisp sans-serif (`Arial`/`DejaVu Sans`) for web-embedded 300 DPI figures; true HTML `<sub>`/`<sup>` and pure-CSS `.eq-display` equations; zero `·` middle-dot separators.
- **Anti-Wall-of-Text & Reader Clarity**: Fixed 5-section narrative with sticky TOC, plain-language KPI cards, equal-cohort positive naming, zero bare option codes with 1-to-1 chart-table strategy alignment, single-metric visual restraint, table word-break protection (`.wrap-col` / `.nowrap-col`), and 4-part `.fig-guide` reading guides beneath every figure.
- **Automated & Semantic QA**: `scripts/audit_html_report.py` (v1.5) runs 15 checks covering typography, equation/section/KPI/guide structure, cross-domain plain language, bare option codes, leaked lowercase `snake_case` identifiers, pure `.html` delivery directory hygiene, base64 self-containment, and desktop-equivalent figure legibility — paired with a pre-delivery plaintext + ground-truth cross-audit gate.

## Structure

- `SKILL.md` — Core skill workflow, typography contract, figure craft, semantic cross-audit, and QA checklist (v1.5)
- `assets/report_base.css` — Verified base stylesheet with `@font-face` unicode ranges, `.eq-display`, `.kpi-grid`, `.fig-guide`, and table wrapping rules
- `scripts/audit_html_report.py` — Automated HTML report structural, language, identifier, delivery-directory, and typography auditor (v1.5)

## Quick Audit Usage

```bash
python scripts/audit_html_report.py path/to/report.html
```
