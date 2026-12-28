# Demo Video Script & Recording Guide (5 Minutes)

> Record this walkthrough in **1920×1080** using **OBS Studio** or Windows **Xbox Game Bar (`Win + G`)** and save as `docs/demo_video.mp4` (or upload to YouTube/Loom and link in `README.md`).

| Timestamp | Section | On-Screen Visual | Narration Key Points |
|---|---|---|---|
| `0:00 – 0:35` | **1. Business Problem** | `README.md` + Excel Row 29 spec | Introduce Project 28 (*Website Traffic and User Behaviour Analysis*). Explain why bot traffic, mixed timezones, and bad sessionisation distort marketing KPIs. |
| `0:35 – 1:15` | **2. Architecture & Star Schema** | Open `docs/star_schema.svg` | Walk through the Kimball star schema: `fact_sessions` (session grain), `fact_web_events` (event grain), and 6 dimensions including role-playing `dim_page` and dual UTC/local time. |
| `1:15 – 2:10` | **3. Python ETL & Test Suite** | Terminal: run `generate_raw_data`, `clean_and_sessionise`, `unittest` | Show raw clickstream cleaning (15,760 raw → 15,657 clean), 3-rule bot filtering, timezone normalisation, 30-min sessionisation, and **12/12 unit tests passing**. |
| `2:10 – 2:55` | **4. Oracle SQL & Reconciliation** | Open `sql/03_etl_transform.sql` & `reports/manual_verification_20_sessions.md` | Highlight `LAG()` + `SUM() OVER ()` sessionisation, funnel/bounce queries, reporting views, and **0.00% discrepancy** between Python and SQL across all 9 metrics. |
| `2:55 – 4:25` | **5. Interactive Dashboard Demo** | Open `dashboard/index.html` in browser | Switch live slicers (Channel, Device, Country, Bot Filter toggle **Human Only vs All Traffic**). Show Tabs 1–4: KPIs, 7-day trend, 5-stage funnel, sortable top pages, and **Local vs UTC heatmap**. |
| `4:25 – 5:00` | **6. Key Insights & Next Steps** | Open `reports/insights_summary.md` | Summarise top 3 findings (bot inflation impact, mobile bounce/latency gap, Pricing → Checkout drop-off) and actionable Q4 recommendations. |

## Pre-Recording Checklist
- [ ] Run `python -m src.clean_and_sessionise && python -m src.verify_reconciliation && python -m src.build_dashboard`
- [ ] Open browser tabs beforehand: `dashboard/index.html`, `docs/star_schema.svg`, `reports/insights_summary.md`
- [ ] Set browser zoom to `100%` and hide bookmarks bar
- [ ] Verify audio mic level and record at 30 fps
