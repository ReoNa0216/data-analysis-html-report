# data-analysis-html-report

Agent skill for designing, writing, revising, and auditing self-contained Chinese data-analysis and engineering-plan HTML reports for domain experts.

## Highlights

- **Typography & Math**: `SimSun` for Chinese prose/curly quotes + `Times New Roman` for Latin/numbers/equations; crisp sans-serif (`Arial`/`DejaVu Sans`) for web-embedded 300 DPI figures; true HTML `<sub>`/`<sup>` and pure-CSS `.eq-display` equations; zero `·` middle-dot separators.
- **Anti-Wall-of-Text & Anti-Defensive Writing**: Fixed 5-section narrative with sticky TOC, plain-language KPI cards, split-dimension budget tables, table word-break protection (`.wrap-col` / `.nowrap-col`), and 4-part `.fig-guide` reading guides beneath every figure.
- **Automated QA**: `scripts/audit_html_report.py` checks typography, equation/section/KPI/guide structure, base64 self-containment, and desktop-equivalent figure font readability.

## Structure

- `SKILL.md` — Core skill workflow, typography contract, figure craft, and QA checklist (v1.4.2)
- `assets/report_base.css` — Verified base stylesheet with `@font-face` unicode ranges, `.eq-display`, `.kpi-grid`, `.fig-guide`, and table wrapping rules
- `scripts/audit_html_report.py` — Automated HTML report structural and typography auditor

## Quick Audit Usage

```bash
python scripts/audit_html_report.py path/to/report.html
```
