# Power BI Dashboard Build Guide (`.pbix` Blueprint)

> **Environment Note:** Microsoft Power BI Desktop is not installed in this build environment, so a proprietary binary `.pbix` archive cannot be compiled here. Everything required to build and refresh the exact 4-page `.pbix` report in **~15 minutes** is pre-built in `data/powerbi/` and `powerbi/`, and an immediately runnable interactive web replica is live at [`dashboard/index.html`](../dashboard/index.html).

## 1. Data Loading (2 minutes)
1. Open **Power BI Desktop** → **Transform Data** → **Manage Parameters** → create text parameter `DataFolderPath` pointing to `<repo>/data/powerbi/` (ending with `\`).
2. Import all 8 clean CSV tables from `data/powerbi/`:
   - `fact_sessions.csv` (primary fact table)
   - `clean_web_events.csv` (event-level fact table)
   - `dim_date.csv`, `dim_time.csv`, `dim_page.csv`, `dim_traffic_source.csv`, `dim_device.csv`, `dim_user.csv`
   - (Alternatively, connect directly to Oracle Database and select the `vw_*` views in `sql/05_reporting_views.sql`.)
3. Apply the custom corporate theme: **View → Themes → Browse for themes → `powerbi/theme.json`**.

## 2. Star-Schema Relationships
| From (Many) | To (One) | Cardinality | Cross-Filter |
|---|---|---|---|
| `fact_sessions[date_key_utc]` | `dim_date[date_key]` | Many-to-One | Single |
| `fact_sessions[session_hour_utc]` | `dim_time[hour_key]` | Many-to-One | Single |
| `fact_sessions[source_key]` | `dim_traffic_source[source_key]` | Many-to-One | Single |
| `fact_sessions[device_key]` | `dim_device[device_key]` | Many-to-One | Single |
| `fact_sessions[landing_page_key]` | `dim_page[page_key]` | Many-to-One (Active) | Single |
| `fact_sessions[exit_page_key]` | `dim_page[page_key]` | Many-to-One (Inactive) | Single |
| `fact_sessions[user_key]` | `dim_user[user_key]` | Many-to-One | Single |
| `clean_web_events[session_id]` | `fact_sessions[session_id]` | Many-to-One | Single |

> **Tip:** Right-click `dim_date` → **Mark as date table** (`full_date`).

## 3. Add DAX Measures
Copy measures from [`powerbi/dax_measures.dax`](dax_measures.dax) into a dedicated `_Measures` table.

## 4. Hierarchies for Drill-Down
1. **Date Hierarchy:** `year` → `quarter` → `month_name` → `full_date`
2. **Traffic Source Hierarchy:** `channel` → `utm_source` → `utm_medium` → `utm_campaign`
3. **Page Hierarchy:** `page_category` → `page_path`
4. **Device Hierarchy:** `device_category` → `os_name` → `browser_name`

## 5. Report Pages (4 Pages)

### Page 1 — Executive Traffic Overview
- **Global Slicers (top strip, synced across all pages):** Date Range (`dim_date[full_date]`), Traffic Channel (`dim_traffic_source[channel]`), Device Category (`dim_device[device_category]`), Country (`fact_sessions[country_name]`), Visitor Type (`New`/`Returning`), **Bot Filter** (`fact_sessions[is_bot]` defaulted to `0 = Human`).
- **6 KPI Cards:** Human Sessions, Unique Visitors, Bounce Rate %, Avg Session Duration, Conversion Rate %, Total Revenue USD.
- **Visuals:**
  - Clustered Line + Column Chart: Daily Sessions & 7-Day Rolling Avg (drill-down via Date Hierarchy)
  - Horizontal Bar Chart: Sessions & Bounce Rate by Channel (drill-down via Source Hierarchy)
  - Donut Chart: Device Category Share (Desktop / Mobile / Tablet)
  - Filled Map / Bar Chart: Sessions by Country

### Page 2 — Conversion Funnel & Top Pages
- **Visuals:**
  - Funnel Chart: `Funnel S1 Landing` → `S2 Product View` → `S3 Pricing / Cart` → `S4 Checkout Start` → `S5 Conversion`
  - KPI Strip: Step-to-step Drop-Off % cards
  - Sortable Table / Matrix: Top 15 Pages (Pageviews, Unique Visitors, Entrances, Exit Rate %, Avg Scroll %, Avg Load ms) with conditional data bars
  - Scatter Plot: Landing Page Bounce Rate vs. Conversion Rate (bubble size = entries)

### Page 3 — Acquisition & Device Performance
- **Visuals:**
  - Matrix (expandable drill-down): Channel → Source → Medium → Campaign (Sessions, Share %, Bounce Rate %, Conversions, Conv Rate %, Revenue)
  - Clustered Bar: Desktop vs. Mobile Bounce Rate, Conv Rate & Avg Load Time (ms)
  - Column Chart: New vs. Returning Visitor Sessions & Conversion Rate

### Page 4 — Behaviour Heatmap & Data Quality Audit
- **Visuals:**
  - Matrix Heatmap: Day of Week × Hour of Day (Visitor **Local Time** vs. toggleable **UTC** bookmark!)
  - Stacked Column: Bot Sessions by Reason (`known_bot_ua`, `high_frequency_burst`, `suspicious_path`)
  - Table: Timezone Distribution & Midnight Date-Boundary Shifts (`tz_date_shifted = 1`)
  - Reconciliation KPI Card: Raw vs Clean vs Sessionised Event Conservation Check

## 6. Verification Checklist After Building `.pbix`
With `is_bot = 0` selected and no date filter applied, Page 1 cards MUST match `reports/reconciliation_report.json`:
- Human Sessions = **5,973**
- Bounce Rate = **51.38%**
- Converted Sessions = **344** (**5.76%**)
- Total Revenue = **$267,624.00**
- Funnel Stages = **5,973 → 2,471 → 1,447 → 653 → 344**
