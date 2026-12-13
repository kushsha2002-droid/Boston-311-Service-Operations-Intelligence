# Boston 311 | Service Operations & Performance Intelligence

[![Portfolio tests](https://github.com/kushsha2002-droid/Boston-311-Service-Operations-Intelligence/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kushsha2002-droid/Boston-311-Service-Operations-Intelligence/actions/workflows/ci.yml)

Independent analytics portfolio project using 614,547 real City of Boston service requests opened in 2023–2024. Built to identify service delivery bottlenecks and prioritize an evidence-based operational review.

[Live interactive dashboard](https://kushsha2002-droid.github.io/Boston-311-Service-Operations-Intelligence/) · [Offline HTML demo](index.html) · [Executive decision brief](docs/executive_recommendations.md) · [Public aggregate data](public_data/) · [Snowflake mart reconciliation](docs/snowflake_mart_reconciliation.csv)

![Power BI executive KPI preview (cropped)](screenshots/powerbi-executive-kpis.png)

## Key findings

| Metric | Result |
|---|---:|
| Unique requests | 614,547 |
| Recorded closed by cutoff | 535,940 |
| Evaluable target cases | 482,187 |
| Due-date attainment | 73.13% |
| Missed targets | 129,569 |
| Historical overdue cases | 46,848 |
| BTDT Parking Enforcement misses | 51,632 |
| 2024 seasonal baseline MAE reduction | 51.6% |

**Recommended action:** Review BTDT Parking Enforcement routing, repeats and closure practices with operational owners. This department-service pair accounts for 51,632 missed targets and 14,905 historical overdue cases. Recommendations are proposed, not implemented. Forecast accuracy is a historical benchmark, not a realized service improvement.

## Architecture

```mermaid
flowchart LR
 A[Official annual CSVs] --> B[Python cleaning and audit]
 B --> C[Private normalized fact]
 C --> D[Databricks: 8 Delta tables]
 C --> E[Snowflake raw table]
 E --> F[dbt: 4 models and 6 tests]
 C --> G[Private aggregate Power BI model]
 B --> H[Public aggregate demo]
```

Databricks and Snowflake are parallel implementations using the same normalized Python projection. This is not a claimed production integration or a raw Spark ingestion pipeline.

## Verified implementation

- Python: 614,547 unique requests, eight audit checks; source hashes in [audit](docs/source_audit.json).
- Databricks: eight Delta tables, an AI/BI dashboard and reconciled KPI totals. [Notebook with saved validation and selected query outputs](databricks/Boston_311_Lakehouse.ipynb).
- Snowflake: 614,547 rows loaded, zero ingestion errors. dbt Core executed four table models and six tests, PASS=10 WARN=0 ERROR=0 SKIP=0. Three marts reconcile.
- Power BI: four interactive report pages, 36 visuals and DAX measures reconciled against warehouse totals. Private PBIP and detailed aggregate input intentionally excluded. [Service delivery](screenshots/powerbi-service-delivery.png) · [Neighborhood](screenshots/powerbi-neighborhood.png) · [Forecasting](screenshots/powerbi-forecasting.png).
- Public demo: interactive HTML dashboard on GitHub Pages, with monthly demand, selected aggregate rankings and historical forecast comparisons.

![dbt lineage](screenshots/dbt-lineage.png)
![dbt build output](screenshots/dbt-build.png)

## Reproduce locally

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate it using the command for your operating system:

- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

Install dependencies, run tests and rebuild the analytical dataset:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python src/download.py
python src/pipeline.py data/raw/311_2023.csv data/raw/311_2024.csv --out outputs
```

The pipeline writes local results to the ignored `outputs/` directory. For warehouse deployment, see the [Databricks notebook](databricks/Boston_311_Lakehouse.ipynb) and [Snowflake/dbt setup](dbt/README.md). Cloud execution requires a writable workspace, private staging and authorized credentials. Keep detailed data and credentials out of version control.

## Scope and limitations

Source: [Analyze Boston — 311 Service Requests](https://data.boston.gov/dataset/311-service-requests), legacy 2023 and 2024 annual resources. Cohort opens 2023-01-01 to 2024-12-31; exclusive cutoff 2025-01-01. This is a retrospective reconstruction from available recorded dates, not a contemporary snapshot. Due-date attainment is met / evaluable, excludes missing or invalid targets and is not the official city SLA. Historical overdue is cohort-limited and not current backlog. Recorded closure does not prove service completion. Neighborhood volumes are not per-capita or equity measures. Demand forecast compares 2023 same-month and 2023 mean baselines on 12 held-out 2024 months; no causal, staffing or savings claims.

## Public release policy

Only citywide monthly totals and selected high-volume single-dimension rankings are released; counts from 1 to 9 in the released numeric summary fields are suppressed. No case IDs, addresses, exact locations, free text, full department-month/service cross-tabs, private Power BI dataset, or credentials are included. This is a conservative release design, not a formal anonymization guarantee. The executive screenshot is cropped to avoid low-volume department labels. Private report details and full interactivity remain local. Databricks notebook outputs are limited to aggregate validation messages and selected high-volume results; the private volume path, workspace metadata and remaining query rows are omitted.
