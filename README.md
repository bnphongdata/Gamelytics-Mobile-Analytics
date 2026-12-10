# Gamelytics Mobile Analytics — A/B Test Forensics & Statistical Evaluation (Python / SciPy)

![Python](https://img.shields.io/badge/Python-3.12%2B-1E3A5F)
![Engine](https://img.shields.io/badge/Stats-SciPy%20%2B%20Bootstrap-0F766E)
![QA](https://img.shields.io/badge/QA-Ruff%20%2B%20Pytest-4B7BEC)
![License](https://img.shields.io/badge/License-MIT-64748B)
![Author](https://img.shields.io/badge/Author-B%C3%B9i%20Nh%E1%BA%A5t%20Phong-1E3A5F)

> **TL;DR:** Forensic A/B test evaluation across **404,770 unique mobile users** (`ab_test.csv`, 50/50 split, SRM `p = 0.375`). While Group B shows a nominal `+5.26%` ARPU lift (`26.75` vs `25.41`), it is **statistically inconclusive** (Welch `p = 0.533`, 5,000-resample Bootstrap 95% CI `[-3.05, +5.42]`) and suffers a **`-0.063 pp` conversion drop** (`p = 0.035`). Distribution forensics reveal that **123 whale payers (`37,293–37,433`) generate `89.4%` (`4,590,252`) of Group A's revenue**, whereas Group B lifts standard payers (`1,805` users) ~10x into `2,000–4,000` with zero whales above `4,000`. Built by **Bùi Nhất Phong** (`bnphongdata`).

## Table of Contents

- [Executive Summary & Key Metrics](#executive-summary--key-metrics)
- [Architecture & Analytical Workflow](#architecture--analytical-workflow)
- [Data Quality & Reconciliation Summary](#data-quality--reconciliation-summary)
- [Key Analytical Findings](#key-analytical-findings)
- [Visual Analytics Gallery](#visual-analytics-gallery)
- [Deliverables & Repository Structure](#deliverables--repository-structure)
- [Quickstart & Reproduction](#quickstart--reproduction)
- [Citation, Author & License](#citation-author--license)

## Executive Summary & Key Metrics

| Metric / Test | Group A (Control) | Group B (Test) | Delta (B - A) | Statistical Verdict |
|---|---:|---:|---:|---|
| **Users (`n`)** | `202,103` (`49.93%`) | `202,667` (`50.07%`) | `+564` | SRM Chi-square `p = 0.375` (**PASS**) |
| **Paying Users** | `1,928` (`1,805` std + `123` VIP) | `1,805` (`1,805` std + `0` VIP) | `-123` | Exact same standard payer count (`1,805`) |
| **Conversion Rate (CR)** | `0.954%` (`[0.913%, 0.997%]`) | `0.891%` (`[0.851%, 0.932%]`) | `-0.063 pp` (`-6.64%`) | Two-prop `z = -2.11`, **`p = 0.035`** (Significant drop) |
| **Total Revenue** | `5,136,189` | `5,421,603` | `+285,414` (`+5.56%`) | Equivalent to just **8 VIPs** (`37.3k` avg) |
| **ARPU (All Users)** | `25.41` (`SD: 920.77`) | `26.75` (`SD: 287.32`) | `+1.34` (`+5.26%`) | Welch `p = 0.533`; Boot 95% CI `[-3.05, +5.42]` (**NS**) |
| **ARPPU (Mean, Payers)** | `2,664.00` (`SD: 9,049.04`) | `3,003.66` (`SD: 572.62`) | `+339.66` (`+12.75%`) | Welch `p = 0.100`; Boot 95% CI `[-79.0, +747.7]` (**NS**) |
| **ARPPU (Median / IQR)** | `311` (`IQR: 104`) | `3,022` (`IQR: 965`) | `+2,711` | Mann-Whitney `p < 0.001`, Cliff's `|δ| = 0.872` (**Large**) |
| **Payer Gini Coefficient** | `0.841` (Extreme concentration) | `0.110` (Uniform band) | `-0.731` | `89.4%` of A revenue from `6.38%` of A payers |

## Architecture & Analytical Workflow

```mermaid
flowchart LR
    A["Raw CSV (ab_test.csv, 404,770 rows)"] --> B["Defensive Audit (Nulls, Dups, SRM, Deciles)"]
    B --> C["Parametric & Non-Parametric Tests (Welch, z-test, MWU, 5k Bootstrap)"]
    C --> D["Bimodal & Concentration Forensics (Gini, Lorenz, 123-VIP Sensitivity)"]
    D --> E["Outputs (JSON/CSV), 4x 200-DPI PNGs & Vietnamese Executive DOCX"]
```

| Layer | Tooling | Rationale (Tier A Right-Sized) |
|---|---|---|
| **Ingestion & Audit** | `pandas` + `numpy` | Single `4.35 MB` `;`-delimited CSV (`404,770` rows) fits cleanly in memory without distributed overhead |
| **Statistical Engine** | `scipy.stats` + vectorized `numpy` | Exact SRM Chi-square, Wilson 95% CI, Welch t-test, Mann-Whitney U, Cliff's Delta, Gini, and 5,000-resample Bootstrap |
| **Visuals & Executive Doc** | `matplotlib` + `python-docx` | 200-DPI colorblind-safe charts + concise Vietnamese executive `.docx` report |
| **Quality Gate** | `pytest` + `ruff` | Automated reconciliation assertions and lint checks |

## Data Quality & Reconciliation Summary

| Gate | Verified Result | Status |
|---|---|---|
| Raw → Clean Row Count | `404,770` → `404,770` (`0` dropped) | PASS |
| Unique `user_id` (`1..404,770`) | `404,770` (`0` duplicates, `0` cross-group) | PASS |
| Null / Negative / Fractional Revenue | `0` nulls, `0` negative, `0` fractional | PASS |
| Total Revenue Reconciliation | `545,937 (A Std) + 4,590,252 (A VIP) + 5,421,603 (B) == 10,557,792` | PASS |

Full lineage details are documented in [docs/data_lineage_and_cleaning.md](docs/data_lineage_and_cleaning.md).

## Key Analytical Findings

1. **Randomization is Healthy (No SRM, No ID Bias):** Traffic split is `49.93%` vs `50.07%` (`p = 0.375`), balanced uniformly across all 10 `user_id` deciles (`p = 0.374`). The `123` Group A VIPs appear across every decile (`4–21` per decile, `p = 0.055`), ruling out a single corrupted ID batch.
2. **Group A Splits Across an Absolute Chasm (`401` to `37,292`):** `1,805` Group A payers spent `200–400` (`545,937`, `10.6%` of A revenue), while `123` VIPs spent `37,293–37,433` (`4,590,252`, `89.4%` of A revenue). Zero Group A users spent between `401` and `37,292`.
3. **Group B Lifts Standard Payers ~10x but Loses All `37k` VIPs:** Group B has `1,805` payers spending uniformly between `2,000` and `4,000` (`Median = 3,022`, `Gini = 0.110`), generating `5,421,603` (`+4,875,666` vs Group A's standard tier). However, Group B recorded `0` transactions above `4,000`.
4. **Conclusion Flips Completely Under Sensitivity Check:** Excluding Group A's `123` VIPs turns conversion rates identical (`0.894%` vs `0.891%`, `p = 0.918`) and makes Group B win ARPU by `+889.7%` (`26.75` vs `2.70`, `p < 1e-300`). Conversely, if the `123` VIPs represent genuine high-tier purchases, just **8 additional VIPs** in Group A erase Group B's entire `+285,414` lead.

## Visual Analytics Gallery

| KPI & Conversion Overview | Bimodal Payer Chasm (`401–37,292` Gap) |
|---|---|
| ![Comparison of ARPU with 5,000-resample Bootstrap CI and Paying Conversion Rate with Wilson 95% CI between Group A and Group B](reports/figures/fig1_kpi_and_conversion.png) | ![Log-scale histogram exposing Group A bimodal split between 200-400 standard payers and 37,293-37,433 whales versus Group B 2,000-4,000 payers](reports/figures/fig2_payer_bimodal_chasm.png) |
| **Lorenz Inequality & Revenue Mix** | **Whale Sensitivity & `user_id` Decile Balance** |
| ![Lorenz concentration curve showing Gini 0.841 in Group A vs 0.110 in Group B alongside stacked revenue contribution by payer tier](reports/figures/fig3_lorenz_and_revenue_mix.png) | ![Sensitivity comparison of ARPU with and without 123 Group A whales plus decile-level traffic and whale uniformity check](reports/figures/fig4_sensitivity_and_deciles.png) |

## Deliverables & Repository Structure

- **Power BI Desktop & Mobile Dashboard (`.pbip` + TMDL + PBIR):** [GamelyticsAB.pbip](bi/powerbi_project/GamelyticsAB.pbip) (`NavyIceBentoTheme`, `BottomRight` drop shadows, 4 pages including dedicated `Giao diện Mobile` + 49 native `mobile.json` phone layouts, Star Schema Gold CSVs in `bi/powerbi_project/data/`)
- **Vietnamese Executive Report:** [reports/Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.docx](reports/Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.docx)
- **Machine-Readable Audit & Summary:** [reports/outputs/ab_test_summary.json](reports/outputs/ab_test_summary.json), [reports/outputs/data_quality_audit.json](reports/outputs/data_quality_audit.json), [reports/outputs/segment_summary.csv](reports/outputs/segment_summary.csv), [reports/outputs/uid_decile_diagnostics.csv](reports/outputs/uid_decile_diagnostics.csv)
- **Lineage Log:** [docs/data_lineage_and_cleaning.md](docs/data_lineage_and_cleaning.md)

<details>
<summary>Repository Tree</summary>

```text
├── ab_test.csv
├── bi/
│   └── powerbi_project/
│       ├── data/ (Gold Star Schema CSVs)
│       ├── GamelyticsAB.pbip
│       ├── GamelyticsAB.SemanticModel/ (TMDL)
│       └── GamelyticsAB.Report/ (PBIR 2.0.0 + 49 mobile.json)
├── docs/
│   └── data_lineage_and_cleaning.md
├── LICENSE
├── pyproject.toml
├── README.md
├── reports/
│   ├── Bao_Cao_Phan_Tich_AB_Test_Gamelytics_VI.docx
│   ├── figures/
│   │   ├── fig1_kpi_and_conversion.png
│   │   ├── fig2_payer_bimodal_chasm.png
│   │   ├── fig3_lorenz_and_revenue_mix.png
│   │   └── fig4_sensitivity_and_deciles.png
│   └── outputs/
│       ├── ab_test_summary.json
│       ├── data_quality_audit.json
│       ├── segment_summary.csv
│       └── uid_decile_diagnostics.csv
├── run_all.py
├── src/
│   └── gamelytics_ab/
│       ├── __init__.py
│       ├── analysis.py
│       ├── build_pbir_report.py
│       ├── charts.py
│       ├── export_pbi_gold.py
│       ├── report_docx.py
│       ├── stats_helpers.py
│       └── validate_pbi.py
└── tests/
    ├── test_pbi_bindings.py
    └── test_stats_and_pipeline.py
```

</details>

## Quickstart & Reproduction

```bash
uv sync --dev
uv run python run_all.py
uv run python -m gamelytics_ab.validate_pbi
uv run pytest -v
uv run ruff check src tests run_all.py
```

## Citation, Author & License

- **Author:** **Bùi Nhất Phong** (`@bnphongdata`)
- **Dataset:** Gamelytics Mobile Analytics (`ab_test.csv`, `n = 404,770`)
- **License:** [MIT License](LICENSE)
