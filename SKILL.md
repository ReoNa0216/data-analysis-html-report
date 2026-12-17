---
name: data-analysis-html-report
description: >-
  Design, write, revise, and audit self-contained Chinese data-analysis and
  engineering-plan HTML reports for domain experts who are not computational
  specialists. Enforces SimSun + Times New Roman in HTML prose/equations,
  crisp sans-serif compact-canvas figures (>=13-14 px desktop-equivalent text),
  zero middle-dot connectors, anti-defensive plain domain language, structured
  micro-blocks, 4-part figure reading guides, and automated HTML QA.
---

# Data Analysis HTML Report (v1.5)

Build clear, publication-grade, self-contained Chinese HTML reports that help domain experts (wet-lab scientists, clinicians, engineers, product or research leads) understand **what was analyzed or designed, how to read every figure, what conclusions hold, and what decision is needed next** without drowning them in jargon, defensive caveats, or walls of prose.

## Dependencies

- **`nature-figure`**: Upstream skill for plotting discipline (Python/R backend, panel alignment, collision audit, restrained palette). Note the **Web Figure Font Floor** override below: do NOT copy print-PDF `5 pt` lower bounds into 980 px web figures.
- **`anti-defensive-writing`**: Coupled editorial standard for calm, direct technical prose (state positive scope once; remove defensive disclaimers, repeated "pending measurement" caveats, and hero verification badges).

## 1. Typography and Punctuation Contract (Hard Rules)

1. **HTML prose & Chinese curly quotes use SimSun (`宋体`)**:
   - Use `@font-face` with explicit `unicode-range` so CJK characters (`U+4E00-9FFF`), fullwidth punctuation (`U+3000-303F`, `U+FF00-FFEF`), and curly quotation marks (`U+2018-2019`, `U+201C-201D`, `U+2014`, `U+2026`) ALWAYS render in `SimSun` / `NSimSun` / `Songti SC`.
2. **HTML English, numbers, inline identifiers, and symbols use Times New Roman**:
   - Use `Times New Roman` for Latin text, digits, units, statistical abbreviations, and inline technical terms inside HTML prose.
   - Reserve monospace strictly for standalone multi-line code blocks.
3. **Web-embedded PNG/SVG figures MUST use crisp sans-serif (`Arial` / `DejaVu Sans`)**:
   - `SimSun + Times New Roman` applies ONLY to browser-rendered HTML prose and pure CSS equations — NEVER apply `SimSun` to matplotlib bitmaps (Windows `simsun.ttc` lacks a true bold face, rendering thin washed-out gray strokes when downscaled).
   - Keep figure canvas width compact (**`10.0–11.0 in`** at 300 DPI, i.e., `3,000–3,300 px`) and figure body text **`>= 11.5–12 pt`** (`12.5–14 pt` bold titles) so that inside a `~980 px` desktop container the rendered text stays **`>= 13–14 px`** equivalent at 100% browser zoom.
   - Use concise English / chemical / numeric on-plot labels (**`<= 4–6 words`** per node, zero Chinese explanatory paragraphs inside PNGs) and place all detailed Chinese explanations inside the browser-native `14.5–15.5 px` 4-part `.fig-guide` below each figure.
4. **Zero middle-dot connectors (`·`, `U+00B7`)**:
   - NEVER use `·` in visible HTML text (titles, badges, TOC links, table cells, or figure subtitles). Use Chinese colons (`：`), parentheses (`（）`), commas (`，`), em-dashes (`——`), or separate tags.
5. **Unified pure-CSS math typography & real sub/superscripts (NO raw `<math>` Cambria Math fallback)**:
   - Render display formulas with `.eq-display`, `.eq-var`, `.eq-fn`, `.eq-op`, `.eq-frac`, `.eq-subsup`, `.eq-cn` from `assets/report_base.css` so variables stay `Times New Roman` and Chinese labels stay `SimSun`.
   - Follow each formula with a two-column plain-Chinese symbol glossary and one concrete intuition sentence.
   - Render inline chemical formulas, charges, isotopes, scientific notation, and subscripted variables with real HTML `<sub>`/`<sup>` (and matching sans-serif mathtext or native sub/superscripts inside figures, e.g., `NH₂`, `D₃C`, `Dₑff`, `10⁻⁹`) — never raw ASCII underscores or unformatted `NH2` / `e-9`.

Use the verified base stylesheet at `assets/report_base.css` as the starting point for every report.

## 2. Plain-Language, Anti-Wall-of-Text, and Anti-Defensive Gate

- **Maximum 2 lines per paragraph or bullet** (target `<= 90–120` Chinese characters per `<p>` or `<li>`; flag anything `> 180` characters).
- **Plain-language KPI cards & cross-domain language hygiene**:
  - Each KPI card contains **1 clear subject (`.label`) + 1 standout primary number (`.val`) + 1 complete, plain-Chinese sentence (`.sub`)**.
  - NEVER invent cryptic two-character shorthand, colloquial metaphors/hyperbole (`硬删`, `硬切`, `套死`, `拉偏`, `锐减`, `拆解`, `洗掉`, `落盘`, `盲飞`, `高尾区`, `去双`, `排双`), false-friend translations (e.g., *non-circular* as `非循环`), or leak lowercase `snake_case` internal code identifiers (`raw_counts`, `pass_basic_qc`, `diff_run`) into ordinary prose or tables.
- **Zero bare option codes & 1-to-1 strategy alignment**:
  - NEVER drop undefined abstract codes (`方案 A/B`, `Scheme A/B`) into KPIs, figures, tables, or Gate cards.
  - When comparing multiple strategies across both a chart and a table, unify numbering (`策略 1（推荐）`, `策略 2`, `策略 3`...), keep top-to-bottom bar order strictly 1-to-1 with table rows, and label every option with an explicit full-dimension template (`[前处理] + [核心规则] + [后处理]`) rather than `"同上"` or omitted rules.
- **Equal-cohort narrative & positive naming**:
  - After expanding a cohort or rerunning an analysis, write from the standpoint of the full active cohort on equal footing rather than framing the report as "new batch vs. old baseline" patch notes.
  - When specific samples or groups differ in protocol, name them explicitly instead of inventing reverse-complement labels (e.g., avoid `"未混合"` or `"非 X 组"` that force readers to invert the set mentally).
- **Statistical scope clarity & closed-loop Gate decisions**:
  - In multi-column percentage tables, explicitly state each column's independent denominator; state interval endpoints unambiguously (e.g., `超过 5% 且不超过 10%` instead of vague `5% 至 10%`); ensure Gate Decision cards specify self-consistent primary vs. sensitivity roles under both the recommended and alternative choices.
- **Bold lead-in + vertical lists**: Start bullets with short bold lead-ins (`.lead`); convert inline `① ② ③` enumerations into separate vertical items.
- **Table width, wrapping & inline-code hygiene**: Cap main prose tables at `<= 5–6` columns (split dense matrices rather than building wide scroll tables); use `word-break: normal; overflow-wrap: break-word;` on wrapped cells (reserve `overflow-wrap: anywhere` strictly for DOIs/URLs) and `white-space: nowrap` on short label/period first columns so Latin words and numeric ranges never split mid-token. Do NOT wrap ordinary numbers, units, or chemical names in grey inline `<code>` pills inside prose — reserve `.hl-num` / `.hl-chem` / `.hl-warn` sparingly for 1–2 load-bearing highlights per card.
- **Anti-defensive posture (coupled with `anti-defensive-writing`)**:
  - Lead with the claim, evidence, and concrete experimental action.
  - On technical-plan and research-briefing reports, replace header "audit/verification badges" (such as `36 篇全本地原文核验`) with concise scope or decision badges; keep full hash/DOI/code audit logs in separate Markdown files.
  - State assumptions and acceptance criteria ONCE in the dedicated table or Section 5 — do NOT repeat "pending measurement", "excluding overhead", or "cannot be equated to..." disclaimers under every figure and paragraph.
- **Judicious authoritative citations**: Cite verifiable primary references (`[1]`, `[2]`) for load-bearing mechanisms, benchmarks, and thresholds in a compact 4-column Reference Table (Number | Author & Venue/Year | DOI | Model & Cited Evidence), strictly ordered by first appearance.
- **Clean final-version delivery & pure output directory**: Deliver a single canonical edition free of revision logs (`v2 升级版`, `取代旧版`). Once a route or baseline is retired, remove it from active plans, budget models, KPIs, and main figures; state the exclusion reason in one calm sentence inside Section 5's exclusion card. Keep the final HTML delivery directory (e.g., `reports/`) exclusively for `.html` files — store intermediate PNG/PDF/SVG figure assets in a separate build directory (e.g., `report_figures/`).

## 3. Fixed 5-Section Narrative Architecture (+ Engineering Plan Variant)

Organize reports into **exactly 5 main `<section class="card">` sections** with a sticky left TOC:

1. **核心结论与待拍板摘要（置顶）**：3–4 high-contrast KPI cards + 3–4 scannable `.clean-list` conclusions + 1 `.gate-box` Decision Card (at most 1–2 concrete decisions affecting the immediate next step).
2. **要解决的问题、现役基线与核心术语导读**：2–3 `.problem-card` blocks + (for engineering/experimental plans) 1 `.note-strip` hardware/data baseline + 1 four-card `.glossary-grid` defining domain terms, units, and metric scopes upfront.
3. **核心方法原理与简洁数学公式**：At most **1–3 genuinely helpful `.formula-card` blocks** (prefer 2) in pure CSS `.eq-display`, paired with symbol glossaries, concrete intuition, and (where relevant) physical timing/error decomposition tables.
4. **关键结果图表、预算与可执行方案表**：3–6 pruned, high-contrast figures (self-contained base64 PNG/SVG with click-to-zoom `#lightbox`) paired immediately with compact scrollable tables — for engineering plans, include: (a) a **split-metric budget table** separating incompatible dimensions (e.g., human labor hours vs. instrument hours), and (b) an **Execution Action | Verification Gate** experiment plan table.
5. **局限边界、排除路线、下一步与精选参考文献**：`.limit-grid` cards (including a concise **明确排除路线** card when routes were retired), a 4-step vertical `.next-steps-box`, and the 4-column Reference Table (with local workspace records listed separately beneath).

## 4. Figure Craft and Panel Necessity Gate

1. **Zero text-wall / slide-like charts**: NEVER put explanatory prose paragraphs or half-canvas bullet lists inside a PNG figure. Keep nodes to `<= 4–6` concise words; use pastel tinted rounded cards with thick colored borders (teal `#0F766E`, blue `#1D4ED8`, amber `#B45309`, purple `#7E22CE`, slate `#475569`) with text contrast `>= 4.5:1`.
2. **No extreme-outlier squashing**: Never allow a single extreme outlier bar or error bar to compress core routes into `< 30%` of the axis width; move out-of-scope or cross-platform comparators to dedicated tables.
3. **Never stack incompatible dimensions**: Never sum or stack human labor hours and instrument occupancy hours (or other distinct physical quantities) into one composite bar. Plot them as side-by-side panels sharing a y-axis, each starting at zero.
4. **Single-metric panel focus, restrained encoding & preserving scientific depth**:
   - Dedicate each panel to one primary quantity — do NOT overload one bar with two unrelated metrics (e.g., bar length = cell count with tip text = removal %) or replace a clean bar + single baseline marker with cramped multi-quantile double-dot dumbbells; drop zero-information panels and simplify legends.
   - Do not stack redundant encoding channels: when color already distinguishes groups cleanly, use one uniform marker shape instead of 5–6 noisy shapes.
   - **Respect domain readers**: do NOT dumb down informative scientific plots into empty cartoons — keep complete, concise English publication-grade `nature-figure` evidence plots and let the 4-part Chinese `.fig-guide` below carry all plain-language interpretation.
5. **Embed font-size metadata when saving PNGs**: When saving matplotlib PNGs, pass `pil_kwargs={"pnginfo": ...}` (or verify `width_px <= 3,600` and `min_font_pt >= 11.5`) so `audit_html_report.py` can verify desktop readability automatically.
6. **Unified schematics for hardware/mechanism comparison**: When comparing multiple experimental setups or instruments whose original paper figures are cluttered or visually inconsistent, author unified editable semantic vector schematics (via `kaini-sci-painting`, marked *Adapted from ...*) inside `.apparatus-gallery` or a dedicated `.fig-block` rather than pasting tiny illegible crops.

## 5. Reader-Friendly 4-Part Figure Reading Guide

Beneath **every** `.fig-block`, render one `.fig-guide` containing **exactly 4 `.guide-box` cards** (2×2 desktop grid, 1-column mobile), with strict 1-to-1 correspondence to the visual elements in that figure:

1. **坐标轴、色块与符号速查**：Translate every English label, unit, color, curve, and card module in plain Chinese.
2. **分步看图方法**：2–3 numbered steps guiding where to look first and what to compare next.
3. **核心结论**：1–2 crisp bullets with bolded numbers directly visible in the figure.
4. **适用条件与验证边界**（`.guide-box.warn`）：1 concise bullet stating the exact condition or verification target relevant to that figure (never copy-pasted boilerplate caveats).

## 6. Automated QA and Visual Preflight

After generating or revising any HTML report, ALWAYS run:

```bash
python scripts/audit_html_report.py path/to/report.html
```

Fix every `FAIL` and inspect every `WARN` before delivery:
- Zero `·` (`U+00B7`) occurrences in visible text;
- `@font-face` SimSun `unicode-range` (`U+201C-201D` + CJK) and `Times New Roman` present;
- Pure CSS `.eq-display` equations used (zero raw `<math>`), count `<= 3`;
- Exact 5 main `<section class="card">` sections verified;
- KPI cards complete (`.label` + `.val` + `.sub`) and screened by the cross-domain `plain_language_gate`;
- Zero undefined bare option codes (`no_bare_option_codes`) and zero leaked lowercase `snake_case` code identifiers in prose/tables (`no_leaked_code_identifiers`);
- Every `.fig-block` contains exactly 1 `.fig-guide` with 4 `.guide-box` cards;
- Clean delivery directory with no sibling `figures/` folders or loose `.png`/`.pdf`/`.svg` artifacts (`clean_delivery_directory`; pass `--skip-dir-check` only for scratch runs);
- Every `<img>` is self-contained base64; PNG pixel widths (`<= 4,000 px`) and desktop 980 px equivalent font size (`>= 12.5 px` when declared) checked;
- Zero unrendered braces (`{{`, `}}`) and `<p>/<li>` length `<= 180` chars;
- **Mandatory plaintext + ground-truth semantic cross-audit**: `audit_html_report.py` PASS verifies layout and surface hygiene only — never statistical or logical truth. Before final delivery, extract visible plain text alongside upstream summary ground-truth tables and perform an independent cross-check confirming: (a) 100% numeric agreement across KPIs, figures, tables, and prose; (b) complete comparison scopes (no omitted exclusion counts or intermediate steps); (c) calibrated claims matching evidence strength; and (d) closed-loop Gate decision branches.
- **Mandatory visual preflight**: Capture headless Edge/Playwright screenshots at desktop (`1440×900`) and mobile (`390×844`), verify zero horizontal overflow, confirm no table cells split Latin words or numeric ranges awkwardly, and visually inspect the Hero/KPIs, Section 2 glossary, and every figure at actual 100% browser zoom — confirming a reader can immediately read **what to test, how to judge, and what decision is needed** without zooming or squinting.

## Iteration Log

- **v1.5 (2026-12-17)**: Crystallized 6 non-redundant cross-domain standards from multi-round wet-lab report iterations: (1) pure HTML delivery directory (`clean_delivery_directory`, `--skip-dir-check`); (2) equal-cohort narrative & positive naming (ban reverse-complement shorthand); (3) zero bare option codes (`no_bare_option_codes`) + explicit full-dimension strategy templates aligned 1-to-1 between figures and tables; (4) single-metric panel focus, restrained visual encoding (no redundant multi-shape clutter), and preserving full English `nature-figure` plots without dumbing down; (5) cross-domain `plain_language_gate` + `no_leaked_code_identifiers` (lowercase `snake_case` guard ignoring uppercase sample IDs, URLs/DOIs, and `<code>`/`<pre>`), plus explicit table denominators, unambiguous interval endpoints, and closed-loop Gate branches; (6) pre-delivery plaintext + ground-truth semantic cross-audit gate.

- **v1.4.2 (2026-12-02)**: Added table word-break protection (`word-break: normal; overflow-wrap: break-word;` + `.nowrap-col` in `report_base.css`) and real `<sub>`/`<sup>` / figure sub-superscript hygiene for chemical formulas, charges, and subscripted variables.

- **v1.4.1 (2026-12-02)**: Added table column ceiling (`<= 5–6` cols), inline `<code>` noise ban on ordinary prose terms/numbers, and unified semantic vector schematic guidance (via `kaini-sci-painting`) for cluttered multi-paper apparatus comparisons.
- **v1.4 (2026-11-30)**: Closed 7 real-world readability gaps diagnosed by Round-6 cross-audit: (1) plain-language KPI & anti-jargon gate; (2) strict HTML-serif vs. web-PNG sans-serif boundary (`10–11 in` width, `>= 11.5–12 pt` text -> `>= 13–14 px` at 980 px); (3) hard bans on text-wall slides inside PNGs, outlier axis squashing (`< 30%`), and stacking incompatible dimensions (human vs. instrument hours); (4) upgraded `report_base.css` KPI contrast (`14–14.5 px`, `#334155`), refined `.fig-guide`, and built-in `.glossary-grid` / `.note-strip`; (5) coupled `anti-defensive-writing` (no hero audit badges or repetitive caveats); (6) added engineering-plan 5-section variant; (7) upgraded `audit_html_report.py` to verify section count, formula count, 4-box figure guides, KPI structure, and PNG pixel width / 980 px equivalent font size.
- **v1.3 (2026-11-26)**: Added Judicious Authoritative Citations and Clean Final-Version Delivery gates.
- **v1.2 (2026-11-26)**: Added Plain-Domain-Terminology Gate; fixed `.eq-frac` and `.wrap-col`.
- **v1.1 (2026-11-26)**: Replaced raw `<math>` with pure CSS `.eq-display` equations.
- **v1.0 (2026-11-26)**: Initial universal release.
