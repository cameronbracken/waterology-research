---
name: waterology-reports
description: >
  Default skill for creating, updating, or formatting technical, scientific,
  analysis, summary, and benchmark reports. Produces a self-contained, portable
  Markdown report bundle (`reports/<slug>-<YYYY-MM-DD>/`) with reproducible
  high-resolution figures, paired collapsible tables, and relative links unless
  an interactive HTML or LaTeX PDF format is explicitly requested.
---

<!-- Generated from skills/reports/SKILL.md. Do not edit. -->

# Reports (Standalone Markdown Report Bundle Default)

Use [writing-style](../waterology-writing-style/SKILL.md) for prose and Markdown delivery. Use this skill whenever asked to make, produce, create, or update an analysis, summary, or benchmark report (preserving an existing report's layout when extending one).

- If an **interactive HTML report** is explicitly requested, also read [interactive-reports.md](references/interactive-reports.md).
- If a **polished LaTeX PDF manuscript or white paper** is requested, use [scientific-writing](../waterology-scientific-writing/SKILL.md), `rules/quarto-conventions.md`, and [compile-latex](../waterology-compile-latex/SKILL.md).

---

## 1. Standalone Report Bundle Architecture

Place every technical, scientific, or benchmark report in `reports/<topic>-<YYYY-MM-DD>/`:

```text
reports/<topic>-<YYYY-MM-DD>/
├── README.md                   # Concise bundle overview and file index linking to the report, data, figures, and scripts
├── <TOPIC>_REPORT.md           # Primary Markdown report
├── results.yaml                # Machine-readable provenance, run parameters, and headline scalar KPIs
├── data/                       # Tabular datasets backing figures and tables (CSV default; Parquet when large or typed)
│   ├── <summary_table>.csv
│   └── ...
├── COMPARISON_MODELS.md        # Optional companion reference for baseline equations and citations
└── figures/                    # 200-DPI Cairo PNG (or SVG) figures
    ├── fig1_<slug>.png
    └── ...
scripts/
└── plot_<topic>_figures.R      # Deterministic script regenerating figures from results.yaml and data/
```

1. **Single source of truth (`results.yaml` + `data/`):** Separate scalar summaries from tabular series so outputs remain readable without JSON quoting noise and avoid YAML 1.1 implicit-typing pitfalls:
   - **`results.yaml`:** Store run provenance, parameters, and headline scalar KPIs only (shallow, roughly `< 100` lines). Always use `yaml.safe_load()` / `yaml.safe_dump(..., sort_keys=False)` in Python (or YAML 1.2 via `ruamel.yaml`) and `yaml::read_yaml()` in R, quoting ISO dates and ambiguous string IDs/codes explicitly. Never store bulk tables or raw ID columns in YAML.
   - **`data/*.csv` (default) vs. `data/*.parquet`:** Save tabular summaries and figure series in `data/*.csv` by default so small tables diff cleanly in Git and render on GitHub/GitLab. Switch a table to `data/*.parquet` whenever any trigger trips: `> 10,000` rows, `> 1 MB` uncompressed, `> 30` columns, or strict schema preservation is required (timezone-aware timestamps, nested columns, or large catalogs with leading-zero string IDs). Plotting scripts (`scripts/plot_<topic>_figures.R` or `.py`) must read directly from `results.yaml` and `data/` (passing explicit string column types for small CSVs containing leading-zero IDs) — never hardcode unverified numbers.
   - Use JSON (`<topic>_results.json`) only when extending an existing JSON-based bundle or when an external tool requires it.
2. **Portable relative links:** Use relative paths (`figures/fig1_...png`, `data/...`, and `../../src/...`) so the bundle works identically locally, on GitHub/GitLab, and in exports.
3. **Bundle `README.md`:** Write `README.md` as a concise landing page—never a verbatim duplicate of `<TOPIC>_REPORT.md`. Give a short introduction/overview of the report (purpose, scope, and headline takeaways) followed by relative links to `<TOPIC>_REPORT.md`, `results.yaml`, `data/` tables, companion docs, `figures/`, and regeneration scripts. Pass `--write-readme` to `scripts/verify_report_bundle.py` to scaffold a starter overview/index, then tailor it as needed.

---

## 2. Document Layout and Paired Collapsible Tables

Follow [`resources/report_template.md`](./resources/report_template.md):

1. **Header metadata block:** `# <Report Title>` followed by compact metadata lines (`**Date:**`, `**Primary Engine / Dataset:**`, `**Core Deliverables:**`).
2. **Executive summary:** Lead with 2 to 4 numbered findings linking to implementation files and headline metrics, separating observed results from interpretation and open work.
3. **1-to-1 pairing of numbered figures and collapsed `<details>` tables:**
   - Every table pairs with a sequentially numbered figure (`Figure 1` / `Table 1` .. `Figure N` / `Table N`).
   - Place the figure and caption first, followed immediately by its collapsed `<details>` table (no `open` attribute), using plain ASCII inside `<summary><strong>...</strong></summary>` (`R^2`, `RMSE`, `KGE`) and LaTeX math only inside captions/body:
     ```markdown
     ![Figure N: Concise Title]({{figures_dir}}/figN_descriptive_slug.png)
     **Figure N:** _(a) Panel A description. (b) Panel B description._

     <details>
     <summary><strong>Table N: Descriptive Table Title (Click to expand)</strong></summary>

     **Table N:** _Caption stating metrics, evaluation window, and sort key._

     | Method | Category | **Primary Metric (Sort Key)** | Secondary Metric |
     | :--- | :---: | :---: | :---: |
     | **`Method A`** | Proposed | **0.882** | 0.940 |

     </details>
     ```

---

## 3. Figure Design and Analytical Depth

Use [`resources/earth_tone_plot_template.R`](./resources/earth_tone_plot_template.R) and [figures](../waterology-figures/SKILL.md) (or [diagrams](../waterology-diagrams/SKILL.md) for conceptual TikZ flowcharts):

1. **Multi-panel 200-DPI figures with Earth-Tone palette:** Group related diagnostics into `(a)`, `(b)`, ... panels using Pine (`#2e6b4e`), Slate (`#3d6b82`), Ochre (`#c4842d`), Terracotta (`#b84a39`), Sage (`#6b9080`), Plum (`#7a5177`), Gold (`#d4a038`), Stone (`#8c857b`), and Charcoal (`#2b2b2b`).
2. **Bar-chart ordering:** Sort unordered categorical bars and paired table rows by the primary metric (`[Sort Key]`). For proposed-family (left) vs external-baseline (right) head-to-head charts split by a vertical red dashed line, sort the left side ascending (`Low -> High`) and the right side descending (`High -> Low`) so the strongest proposed and baseline methods meet at the divider.
3. **Visual inspection + mechanistic diagnostics:** Inspect every generated `.png` with `read_file` to confirm zero label collisions. Alongside aggregate scores (`RMSE`, `KGE`, `CRPS`, `F1`), include domain-appropriate physical, residual, regime, or horizon-decay diagnostics and proactively explain counterintuitive trade-offs using concise callouts (`> [!IMPORTANT]`, `> [!NOTE]`).

---

## 4. Verification

Run [`scripts/verify_report_bundle.py`](./scripts/verify_report_bundle.py) before finishing (pass `--write-readme` to generate a starter overview/index `README.md` if one does not exist yet):

```sh
python3 <skill-directory>/scripts/verify_report_bundle.py path/to/reports/<topic>-<YYYY-MM-DD>/<TOPIC>_REPORT.md
```
