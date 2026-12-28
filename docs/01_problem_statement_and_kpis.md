# Problem Statement & KPI Definitions

**Project No.:** 28  
**Title:** Website Traffic and User Behaviour Analysis  
**Domain:** Operations, IT and supply chain  
**Target Website:** NovaCart Supply (`www.novacart.example`) — B2B Supply Chain SaaS & Hardware Portal  
**Analysis Window:** Q3 2026 (`2026-07-01` to `2026-09-28`, 90 days)

---

## 1. Business Problem Statement

Website clickstream logs are often polluted by **automated bot traffic**, **inconsistent visitor timezones**, **malformed URLs/UTM tags**, and **duplicate events**. Without rigorous sessionisation and bot isolation:
- Marketing teams overestimate traffic and underestimate conversion rates.
- Operations teams struggle to separate quick bounces from satisfied single-page blog readers.
- Product teams cannot pinpoint the exact funnel step where high-intent buyers abandon checkout.
- Global campaigns scheduled in UTC miss peak engagement windows in local regions (e.g., India, US, Europe, APAC).

This project builds an **end-to-end, industry-grade web analytics pipeline** combining **Python sessionisation**, **Oracle SQL analytics & PL/SQL validation**, and **Power BI / interactive dashboarding** to turn raw clickstream events into trusted, reconciled business intelligence.

---

## 2. Project Objectives

1. **Data Hygiene & Bot Filtering:** Deduplicate events, canonicalise URLs/UTMs, repair out-of-bounds latency/scroll metrics, normalise mixed timezones to UTC (while retaining local time), and isolate bot traffic using 3 transparent rules.
2. **Accurate Sessionisation:** Group events into visitor sessions using the industry-standard **30-minute (`1800s`) inactivity timeout** rule in both **Python** and **Oracle SQL (`LAG` + `SUM OVER`)**.
3. **Behaviour & Funnel Analysis:** Compute bounce rates (classic + GA4-style engaged companion), multi-step conversion funnel retention/drop-off, top pages, channel attribution, device gaps, and local-vs-UTC peak-hour heatmaps.
4. **Cross-Tool Reconciliation:** Prove **0.00% discrepancy** between Python and SQL session counts, bounce counts, funnel stages, and revenue, plus provide a manual event-by-event hand check for **20 sample visitors**.

---

## 3. Formal KPI Dictionary

| KPI Name | Exact Formula / Rule | Business Meaning | Grain |
|---|---|---|---|
| **Sessions** | `COUNT(DISTINCT session_id)` where `gap > 1800s` starts a new session (`is_bot = 0`) | Total distinct human visits | Session |
| **Unique Visitors** | `COUNT(DISTINCT visitor_key)` where `visitor_key = user_id ?? 'ANON::' + client_id` | Distinct individuals (logged-in or anonymous) | User |
| **Page Hits / Events** | `COUNT(event_id)` in cleaned human traffic | Total pageviews & key interactions | Event |
| **Pages per Session** | `SUM(event_count) / COUNT(session_id)` | Navigation depth per visit | Session |
| **Classic Bounce Rate %** | `100 × COUNT(sessions with event_count = 1) / COUNT(sessions)` | Share of single-page visits without a second interaction | Session |
| **Engaged Session Rate %** | `100 × COUNT(sessions with hits ≥ 2 OR dur ≥ 10s OR scroll ≥ 60% OR converted = 1) / COUNT(sessions)` | GA4-inspired companion metric distinguishing satisfied blog readers from true bounces | Session |
| **Avg. Session Duration** | `AVG(session_end_utc - session_start_utc)` in seconds | Average elapsed time inside a visit | Session |
| **Exit Rate % (Page)** | `100 × SUM(is_exit) / COUNT(event_id)` per page | Share of visits to a page that ended on that page | Page |
| **Funnel Reach (S1–S5)** | `S1: Landing` → `S2: Product` → `S3: Pricing/Cart` → `S4: Checkout/Demo` → `S5: Conversion` | Sessions reaching each stage of the buyer journey | Session |
| **Step Drop-Off Rate %** | `100 × (S_prev - S_curr) / S_prev` | Percentage of visitors lost between consecutive funnel stages | Funnel |
| **Conversion Rate %** | `100 × SUM(is_converted) / COUNT(sessions)` | Share of sessions completing an order or demo booking | Session |
| **Average Order Value (AOV)** | `SUM(revenue_usd) / COUNT(sessions with revenue_usd > 0)` | Mean revenue per paying order | Order |
| **Bot Traffic Share %** | `100 × COUNT(is_bot = 1) / COUNT(all)` | Share of traffic isolated by UA, burst, or security-probe rules | Event / Session |
| **Timezone Shift Count** | `COUNT(event_date_utc ≠ event_date_local)` | Events whose calendar date changes between visitor local time and UTC | Event |

---

## 4. Key Test Cases & Acceptance Criteria Mapping (Excel Row 29)

| Requirement | Implementation | Verified By |
|---|---|---|
| Bot traffic | 3-rule detector (`known_bot_ua`, `high_frequency_burst`, `suspicious_path`) | `test_bot_detection_all_three_rules`, `reports/data_quality_report.md` |
| Single-page sessions | Classic `is_bounce` + companion `is_engaged_session` | `test_single_page_bounce_and_engaged_distinction` |
| Timezone differences | IST `+05:30`, PDT `-07:00`, EDT, BST, CEST, SGT, JST, AEST, BRT → UTC | `test_timezone_midnight_crossing_ist`, `test_timezone_date_crossing_pdt` |
| Sessions, bounce & funnel correct | Python ETL reconciled against SQL `LAG`/`SUM OVER` | `reports/reconciliation_report.json` (`PASS`, 0.00% diff) |
| Top pages & traffic sources shown | Oracle SQL views, Power BI blueprint, interactive dashboard | `dashboard/index.html`, `sql/04_analytical_queries.sql` |
