# Technical report

## Current deliverable

- **PDF:** `Stock_Market_Prediction_Technical_Report.pdf`
- **LaTeX entry point:** `latex/main.tex`
- **Scope:** methodology, aggregate-results, and per-stock draft covering problem formulation, data, causal features, chronological validation, six model families, metrics, empirical intervals, all-family/champion results, persistence diagnostics, residual analysis, 15 individual stock dashboards, and reproducibility.
- **Verification:** `verification/report.json` records the compiler, page count, PDF hash, and reference/blank-page checks.

This is an intermediate report phase, not the completed final report. Implementation/testing chapters and final appendices are added in later phases.

## Data lineage

The current source artifacts are:

- snapshot `20261123T161855497495Z`;
- experiment `20261123T174735290039Z`;
- 33 generated figures in `figures/`;
- 825 candidate rows and 90 stock-model evaluations in `metrics/`.

All numerical summary macros and dynamic LaTeX tables are generated from those artifacts. The report explicitly retains the unfavorable persistence-baseline result and does not present forecasts as financial advice.

## Build

Install the report Python dependencies and provide Tectonic 0.15.0 (the version used for the verified build):

```bash
backend/backendvenv/bin/python -m pip install -r backend/requirement-report.txt
backend/backendvenv/bin/python reports/build_report.py \
  --tectonic /path/to/tectonic
```

To reuse the existing figures during an edit-only iteration:

```bash
backend/backendvenv/bin/python reports/build_report.py \
  --skip-figures \
  --tectonic /path/to/tectonic
```

Tectonic downloads its TeX bundle on the first compilation. Compiler intermediates are written under the gitignored `reports/.report-cache/` directory. The final PDF is copied to this directory only after compilation succeeds.

## Source map

- `generate_figures.py`: builds every chart from the active snapshot and experiment ledgers.
- `generate_report.py`: validates artifact counts and generates LaTeX facts, tables, and 15 stock-study pages.
- `build_report.py`: runs generation, fixed-pass Tectonic compilation, and PDF checks.
- `latex/chapters/`: editable technical prose and equations.
- `latex/generated/`: generated values, tables, and stock pages; do not edit these manually.
- `latex/references.bib`: bibliography source.

Rebuilding the report does **not** retrain a model or fetch a new market snapshot. The separate commands in the reproducibility chapter create a new experiment and should not be used for a document-only build.
