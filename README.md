# Project 28 — Website Traffic and User Behaviour Analysis

End-to-end web analytics engineering & business intelligence project for **NovaCart Supply** (`www.novacart.example`), built strictly to the **Project 28** specification (*Operations, IT and supply chain* — **Python sessionisation · Oracle SQL funnel & bounce queries · Power BI traffic dashboard**).

> **Zero-Dependency Quickstart:** The entire ETL pipeline, SQL reconciliation check, report generator, interactive dashboard builder, and unit test suite run out-of-the-box on standard Python 3.10+ (`stdlib` + built-in `sqlite3`). Optional `pandas`/`matplotlib`/`jupyter` packages are listed in `requirements.txt` for the interactive notebook.

---

## Headline Verified Metrics (Q3 2026: `2026-06-30` to `2026-09-29` UTC)

| Metric | Value | Notes |
|---|---:|---|
| Raw Clickstream Events | **15,760** | Deliberately includes bots, duplicates, dirty URLs, corrupt timestamps, and 9 timezones |
| Clean Events Retained | **15,657** | 89 duplicates, 6 bad timestamps, 8 future events dropped |
| Bot Traffic Filtered | **2,522 events (16.11%)** / **423 sessions** | 3 rules: known UA (280), burst scraper (85), security probes (58) |
| **Human Sessions** | **5,973** | Across **2,541** unique human visitors |
| **Human Bounce Rate** | **51.38%** | 3,069 single-page sessions (653 engaged readers w/ `scroll ≥ 60%`) |
| **Conversion Funnel** | **5,973 → 2,471 → 1,447 → 653 → 344** | Landing → Product → Pricing/Cart → Checkout → Conversion |
| **Conversion Rate** | **5.76%** | Total Revenue: **$267,624.00** |
| Timezone Date-Boundary Shifts | **1,457 events** | Calendar day changes between visitor local time and UTC |
| **Python vs. SQL Reconciliation** | **PASS (0.00% diff)** | All 9 KPIs verified independently with SQL `LAG()` + `SUM() OVER ()` |
| **Automated Unit Tests** | **12 / 12 PASS** | Covers all fixtures, bounds, bot rules, TZs, timeouts, and SQL parity |

---

## Deliverables Checklist (Mapped to Excel Row 29)

| Deliverable | Status | Location |
|---|---|---|
| Problem statement & KPI definitions | Complete | [`docs/01_problem_statement_and_kpis.md`](docs/01_problem_statement_and_kpis.md) |
| ER / Star-schema diagram | Complete | [`docs/02_star_schema_diagram.md`](docs/02_star_schema_diagram.md), [`docs/star_schema.svg`](docs/star_schema.svg) |
| Python cleaning & sessionisation script | Complete | [`src/clean_and_sessionise.py`](src/clean_and_sessionise.py), [`src/generate_raw_data.py`](src/generate_raw_data.py) |
| Python Jupyter notebook (`pandas`) | Complete | [`notebooks/website_traffic_sessionisation.ipynb`](notebooks/website_traffic_sessionisation.ipynb) |
| Oracle SQL scripts (DDL, load, ETL, queries, views, PL/SQL) | Complete | [`sql/`](sql/) (`01_ddl_schema.sql` – `06_plsql_validation.sql`, `02_load_data_ctl/`) |
| Power BI dashboard assets & blueprint | Complete | [`powerbi/`](powerbi/) (`dax_measures.dax`, `power_query_m_scripts.pq`, `theme.json`, `POWERBI_BUILD_GUIDE.md`) + [`data/powerbi/`](data/powerbi/) |
| Interactive offline web dashboard (live slicers & drill-down) | Complete | [`dashboard/index.html`](dashboard/index.html) *(open directly in any browser)* |
| Data-quality report | Complete | [`reports/data_quality_report.md`](reports/data_quality_report.md), [`reports/data_quality_metrics.json`](reports/data_quality_metrics.json) |
| Manual verification (20 sample visitors) | Complete | [`reports/manual_verification_20_sessions.md`](reports/manual_verification_20_sessions.md), [`reports/reconciliation_report.json`](reports/reconciliation_report.json) |
| Insights summary | Complete | [`reports/insights_summary.md`](reports/insights_summary.md) |
| README & GitHub-ready repo with CI | Complete | `README.md`, `.gitignore`, `.github/workflows/ci.yml` |
| Demo video script & recording guide | Complete | [`docs/03_demo_video_script.md`](docs/03_demo_video_script.md) |

> **Honest Note on Binary Assets:** Microsoft Power BI Desktop (`.pbix`) and `ffmpeg` (`.mp4`) are not installed in this environment, so proprietary binary `.pbix` and recorded `.mp4` files cannot be generated here. You can open [`dashboard/index.html`](dashboard/index.html) immediately for an interactive 4-tab dashboard with live slicers, use [`powerbi/POWERBI_BUILD_GUIDE.md`](powerbi/POWERBI_BUILD_GUIDE.md) to assemble the `.pbix` in ~15 minutes, and follow [`docs/03_demo_video_script.md`](docs/03_demo_video_script.md) for a crisp 5-minute recording.

---

## Repository Structure

```text
website-traffic-behaviour-analysis/
├── run_all.py                          # One-command cross-platform pipeline + test + server runner
├── data/
│   ├── raw/raw_web_events.csv          # Generated raw clickstream (15,760 rows)
│   ├── processed/                      # Clean fact_sessions, clean_web_events & 6 dim_*.csv
│   └── powerbi/                        # Import-ready star-schema CSV copies for Power BI
├── src/
│   ├── config.py                       # Shared rules, bot regexes, funnel map, TZ config
│   ├── generate_raw_data.py            # Reproducible generator + 12 deterministic edge-case fixtures
│   ├── clean_and_sessionise.py         # Cleaning, bot filter, UTC normalisation, 30-min sessionisation
│   ├── verify_reconciliation.py        # Python vs. SQL window-func reconciliation + 20-visitor trace
│   ├── generate_reports.py             # Generates data_quality_report.md & insights_summary.md
│   └── build_dashboard.py              # Builds self-contained dashboard/index.html
├── sql/
│   ├── 01_ddl_schema.sql               # Oracle 19c/21c/23c star-schema DDL + constraints + indexes
│   ├── 02_load_data_ctl/               # SQL*Loader .ctl control files
│   ├── 02_load_sample_data.sql         # Dimension population + smoke-test INSERTs
│   ├── 03_etl_transform.sql            # Pure Oracle SQL sessionisation (LAG + SUM OVER)
│   ├── 04_analytical_queries.sql       # Funnel, bounce, top pages, attribution, heatmaps, cohorts
│   ├── 05_reporting_views.sql          # Power BI-ready Oracle views (vw_*)
│   └── 06_plsql_validation.sql         # PL/SQL reconciliation & DQ assertion procedure
├── powerbi/                            # DAX measures, Power Query M, theme JSON, build guide
├── dashboard/index.html                # Interactive 4-tab HTML dashboard (zero external deps)
├── notebooks/                          # pandas EDA & sessionisation notebook
├── docs/                               # Problem statement/KPIs, star schema (MD + SVG), video script
├── reports/                            # DQ report, insights summary, 20-visitor hand check, JSONs
└── tests/test_pipeline.py              # 12 automated unit & reconciliation tests
```

---

## Run End-to-End (Windows / macOS / Linux)

> **No `pip install` needed!** Requires only **Python 3.10+**.

```bash
# Option A: One command runs everything (generate -> ETL -> SQL check -> reports -> dashboard -> tests)
python run_all.py

# Option B: Run everything AND launch the interactive dashboard at http://127.0.0.1:8000
python run_all.py --serve

# Option C: Run individual stages
python -m src.generate_raw_data
python -m src.clean_and_sessionise
python -m src.verify_reconciliation
python -m src.generate_reports
python -m src.build_dashboard
python -m unittest discover -s tests -v
```

> On macOS/Linux, use `python3` if `python` is not mapped to Python 3.

Open [`dashboard/index.html`](dashboard/index.html) directly in Chrome, Edge, or Firefox (or visit `http://127.0.0.1:8000` after `python run_all.py --serve`) to explore all 4 tabs with live slicers (Date Range, Channel, Device, Country, Visitor Type, and **Bot Traffic Toggle**).
