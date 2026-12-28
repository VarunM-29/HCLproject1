# Data Quality Report — Website Traffic & User Behaviour Analysis

**Dataset Window (UTC):** `2026-06-30` to `2026-09-29`  
**Raw Records Ingested:** `15,760`  
**Clean Records Retained:** `15,657` (`99.35%` retention)  
**Human Events vs. Bot Events:** `13,135` human / `2,522` bot (`16.11%` bot traffic filtered)  
**Human Sessions vs. Bot Sessions:** `5,973` human / `423` bot (`6.61%` bot sessions filtered)

## 1. Record-Level Cleaning & Rejection Summary

| Quality Check | Action Taken | Records Affected | % of Raw |
|---|---|---:|---:|
| Duplicate `event_id` | Dropped (kept first occurrence) | 89 | 0.56% |
| Invalid / null timestamps | Dropped (unparseable ISO-8601) | 6 | 0.04% |
| Future-dated events (`> 2026-09-29Z`) | Quarantined / dropped | 8 | 0.05% |
| Missing `user_id` | Fallback to `ANON::<client_id>` | 225 | 1.43% |
| Malformed / non-canonical URLs | Lowercased host/path, stripped trailing `/` & click IDs | 6,782 | 43.03% |
| Inconsistent UTM casing/whitespace | Lowercased & trimmed | 555 | 3.52% |
| Negative / invalid `page_load_ms` | Set to `NULL` (excluded from latency avg) | 84 | 0.53% |
| Missing `page_load_ms` | Preserved as `NULL` | 116 | 0.74% |
| Extreme `page_load_ms` (`> 15,000 ms`) | Winsorised / capped at `15,000 ms` | 65 | 0.41% |
| Out-of-range `scroll_depth_pct` | Clamped to `[0, 100]` | 150 | 0.95% |
| **Total Dropped Rows** | — | **103** | **0.65%** |

## 2. Key Test Case Audit

### A. Bot Traffic Filtering

| Detection Rule | Bot Events Flagged | Bot Sessions Flagged | Logic |
|---|---:|---:|---|
| Known Bot User-Agent | 1,158 | 280 | Regex match (`Googlebot`, `Bingbot`, `AhrefsBot`, `SemrushBot`, `HeadlessChrome`, `python-requests`, `curl`, etc.) |
| High-Frequency Burst | 1,272 | 85 | Client generates `>= 10` requests within any rolling `10`-second window |
| Suspicious Security Probe | 92 | 58 | Client accesses honeypot paths (`/.env`, `/wp-login.php`, `/xmlrpc.php`, etc.) |
| **Total Bot Filtered** | **2,522** | **423** | Excluded by default in all human KPI views (toggleable for audit) |

### B. Timezone Normalisation & Date-Boundary Shifts

- **Events crossing calendar midnight between visitor local time and UTC:** `1,457` events (`9.31%` of clean events).
- All events are normalised to **UTC** for deterministic chronological ordering and 30-minute sessionisation, while preserving `event_timestamp_local`, `event_date_local`, and `event_hour_local` for local-time UX heatmaps.

| Visitor Timezone | Human Sessions |
|---|---:|
| `Asia/Kolkata` | 1,442 |
| `America/New_York` | 1,286 |
| `America/Los_Angeles` | 756 |
| `Europe/London` | 724 |
| `Europe/Berlin` | 518 |
| `Asia/Singapore` | 444 |
| `Asia/Tokyo` | 342 |
| `Australia/Sydney` | 290 |
| `America/Sao_Paulo` | 168 |
| `UTC` | 3 |

### C. Single-Page Sessions (Classic Bounce vs. Engaged Single-Page)

- **Single-page human sessions:** `3,069` (`51.38%` classic bounce rate).
- **Engaged single-page readers** (`scroll_depth_pct >= 60%`): `653` (`21.3%` of all single-page exits!).
- Tracking both `is_bounce` (classic 1-page rule) and `is_engaged_session` (GA4-inspired companion metric) avoids falsely penalising long-form blog posts that satisfy user intent in one visit.

## 3. Data Quality Scorecard

| Dimension | Score | Notes |
|---|---:|---|
| Completeness | 98.4% | Missing `user_id` safely mapped to `client_id`; null load times excluded from averages |
| Uniqueness | 100.0% | Zero duplicate `event_id` or `session_id` after ETL |
| Validity | 100.0% | All timestamps valid ISO-8601 UTC; scroll in `[0,100]`; load times `> 0` and `<= 15s` |
| Consistency | 100.0% | Python vs. SQL window-function reconciliation passed with `0.00%` error |
| Bot Cleanliness | 100.0% | 3-rule bot filter isolates `2,522` non-human events |
