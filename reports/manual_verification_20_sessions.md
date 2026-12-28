# Manual Verification Report — 20 Sample Visitors & Sessions

This report provides an event-by-event hand-check trace for **20 visitors** (12 deliberate edge-case test fixtures + 8 sampled production visitors) so reviewers can manually verify session counts, 30-minute inactivity splits, timezone date crossings, bot detection, bounce flags, and conversion funnel stages.

## Python vs. SQL Reconciliation Summary

| Metric | Python ETL (`fact_sessions.csv`) | Independent SQL (`LAG` + `SUM OVER`) | Difference | Status |
|---|---:|---:|---:|:---:|
| `total_sessions` | 6,396 | 6,396 | 0.0 | **PASS** |
| `human_sessions` | 5,973 | 5,973 | 0.0 | **PASS** |
| `bot_sessions` | 423 | 423 | 0.0 | **PASS** |
| `human_bounces` | 3,069 | 3,069 | 0.0 | **PASS** |
| `human_s2_product` | 2,471 | 2,471 | 0.0 | **PASS** |
| `human_s3_pricing` | 1,447 | 1,447 | 0.0 | **PASS** |
| `human_s4_checkout` | 653 | 653 | 0.0 | **PASS** |
| `human_s5_convert` | 344 | 344 | 0.0 | **PASS** |
| `human_revenue` | 267,624.0 | 267,624.0 | 0.0 | **PASS** |

**Overall Reconciliation Status:** PASS — 0.00% discrepancy across all metrics.

---

## Event-by-Event Hand Check (20 Visitors)

### 1. `USR-FIX-01` — 1 session(s), 3 clean event(s)
> **Test Focus:** IST (+05:30) midnight crossing: `2026-08-15 01:15+05:30` = `2026-08-14 19:45Z`. Must remain **1 session**.

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0006385` | `2026-08-14T19:45:00Z` | `2026-08-15T01:15:00+05:30` | `Asia/Kolkata` | `/` | page_view | 1 | 62% | $0.00 | No |
| `SES-0006385` | `2026-08-14T19:52:30Z` | `2026-08-15T01:22:30+05:30` | `Asia/Kolkata` | `/products/wms-pro` | page_view | 2 | 78% | $0.00 | No |
| `SES-0006385` | `2026-08-14T20:00:00Z` | `2026-08-15T01:30:00+05:30` | `Asia/Kolkata` | `/pricing` | page_view | 3 | 90% | $0.00 | No |

**Session Result:** `SES-0006385`: hits=3, dur=900s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=1

### 2. `USR-FIX-02` — 1 session(s), 2 clean event(s)
> **Test Focus:** PDT (-07:00) late-night crossing: `2026-08-14 22:50-07:00` = `2026-08-15 05:50Z`. Must remain **1 session**.

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0006386` | `2026-08-15T05:50:00Z` | `2026-08-14T22:50:00-07:00` | `America/Los_Angeles` | `/landing/enterprise-supply` | page_view | 1 | 70% | $0.00 | No |
| `SES-0006386` | `2026-08-15T06:04:00Z` | `2026-08-14T23:04:00-07:00` | `America/Los_Angeles` | `/case-studies` | page_view | 2 | 81% | $0.00 | No |

**Session Result:** `SES-0006386`: hits=2, dur=840s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=1

### 3. `USR-FIX-03` — 2 session(s), 4 clean event(s)
> **Test Focus:** 31-minute inactivity gap between `10:10Z` and `10:41Z`. Must split into **exactly 2 sessions**.

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0006387` | `2026-08-16T10:00:00Z` | `2026-08-16T10:00:00+00:00` | `UTC` | `/` | page_view | 1 | 45% | $0.00 | No |
| `SES-0006387` | `2026-08-16T10:10:00Z` | `2026-08-16T10:10:00+00:00` | `UTC` | `/features` | page_view | 2 | 58% | $0.00 | No |
| `SES-0006388` | `2026-08-16T10:41:00Z` | `2026-08-16T10:41:00+00:00` | `UTC` | `/pricing` | page_view | 3 | 65% | $0.00 | No |
| `SES-0006388` | `2026-08-16T10:46:00Z` | `2026-08-16T10:46:00+00:00` | `UTC` | `/request-quote` | page_view | 3 | 72% | $0.00 | No |

**Session Result:** `SES-0006387`: hits=2, dur=600s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0006388`: hits=2, dur=300s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 4. `USR-FIX-04` — 1 session(s), 2 clean event(s)
> **Test Focus:** Exact 30-minute (1800s) boundary gap. Rule is `gap > 1800s` → stays **1 session**.

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0006389` | `2026-08-17T12:00:00Z` | `2026-08-17T14:00:00+02:00` | `Europe/Berlin` | `/products` | page_view | 2 | 50% | $0.00 | No |
| `SES-0006389` | `2026-08-17T12:30:00Z` | `2026-08-17T14:30:00+02:00` | `Europe/Berlin` | `/products/demand-planner` | page_view | 2 | 66% | $0.00 | No |

**Session Result:** `SES-0006389`: hits=2, dur=1800s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 5. `USR-FIX-05` — 1 session(s), 1 clean event(s)
> **Test Focus:** Single-page quick exit (`scroll = 18%`). Classic bounce = **1**, Engaged = **0**.

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0006390` | `2026-08-18T09:15:00Z` | `2026-08-18T09:15:00+00:00` | `UTC` | `/blog/inventory-guide` | page_view | 1 | 18% | $0.00 | No |

**Session Result:** `SES-0006390`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0

### 6. `USR-FIX-06` — 1 session(s), 1 clean event(s)
> **Test Focus:** Single-page deep reader (`scroll = 88%`). Classic bounce = **1**, Engaged (GA4-style) = **1**.

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0006391` | `2026-08-18T05:50:00Z` | `2026-08-18T11:20:00+05:30` | `Asia/Kolkata` | `/blog/logistics-kpis` | page_view | 1 | 88% | $0.00 | No |

**Session Result:** `SES-0006391`: hits=1, dur=0s, bounce=1, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 7. `USR-FIX-07` — 1 session(s), 6 clean event(s)
> **Test Focus:** Full 5-stage conversion funnel (`/landing` → `/products` → `/pricing` → `/cart` → `/checkout` → `/order-confirmation`, `$1,499`).

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0006392` | `2026-08-19T19:00:00Z` | `2026-08-19T15:00:00-04:00` | `America/New_York` | `/landing/summer-promo` | page_view | 1 | 72% | $0.00 | No |
| `SES-0006392` | `2026-08-19T19:02:15Z` | `2026-08-19T15:02:15-04:00` | `America/New_York` | `/products/wms-pro` | page_view | 2 | 84% | $0.00 | No |
| `SES-0006392` | `2026-08-19T19:05:40Z` | `2026-08-19T15:05:40-04:00` | `America/New_York` | `/pricing` | page_view | 3 | 91% | $0.00 | No |
| `SES-0006392` | `2026-08-19T19:08:20Z` | `2026-08-19T15:08:20-04:00` | `America/New_York` | `/cart` | add_to_cart | 3 | 80% | $0.00 | No |
| `SES-0006392` | `2026-08-19T19:10:05Z` | `2026-08-19T15:10:05-04:00` | `America/New_York` | `/checkout` | begin_checkout | 4 | 95% | $0.00 | No |
| `SES-0006392` | `2026-08-19T19:13:50Z` | `2026-08-19T15:13:50-04:00` | `America/New_York` | `/order-confirmation` | purchase | 5 | 100% | $1499.00 | No |

**Session Result:** `SES-0006392`: hits=6, dur=830s, bounce=0, engaged=1, conv=1, rev=$1499.00, tz_shift=0

### 8. `USR-FIX-08` — 1 session(s), 5 clean event(s)
> **Test Focus:** Known crawler (`Googlebot`). Flagged `is_bot = 1`, `bot_reason = known_bot_ua`.

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0006393` | `2026-08-20T03:00:00Z` | `2026-08-20T03:00:00+00:00` | `UTC` | `/` | page_view | 1 | 0% | $0.00 | YES (known_bot_ua) |
| `SES-0006393` | `2026-08-20T03:00:05Z` | `2026-08-20T03:00:05+00:00` | `UTC` | `/products` | page_view | 2 | 0% | $0.00 | YES (known_bot_ua) |
| `SES-0006393` | `2026-08-20T03:00:10Z` | `2026-08-20T03:00:10+00:00` | `UTC` | `/pricing` | page_view | 3 | 0% | $0.00 | YES (known_bot_ua) |
| `SES-0006393` | `2026-08-20T03:00:15Z` | `2026-08-20T03:00:15+00:00` | `UTC` | `/blog/inventory-guide` | page_view | 1 | 0% | $0.00 | YES (known_bot_ua) |
| `SES-0006393` | `2026-08-20T03:00:20Z` | `2026-08-20T03:00:20+00:00` | `UTC` | `/robots.txt` | page_view | 0 | 0% | $0.00 | YES (known_bot_ua) |

**Session Result:** `SES-0006393`: hits=5, dur=20s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 9. `USR-FIX-09` — 1 session(s), 15 clean event(s)
> **Test Focus:** Disguised Chrome UA firing 15 requests in 3 seconds. Flagged `is_bot = 1`, `bot_reason = high_frequency_burst`.

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0006394` | `2026-08-21T04:12:00Z` | `2026-08-21T04:12:00+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:00Z` | `2026-08-21T04:12:00+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:00Z` | `2026-08-21T04:12:00+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:00Z` | `2026-08-21T04:12:00+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:00Z` | `2026-08-21T04:12:00+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:01Z` | `2026-08-21T04:12:01+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:01Z` | `2026-08-21T04:12:01+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:01Z` | `2026-08-21T04:12:01+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:01Z` | `2026-08-21T04:12:01+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:01Z` | `2026-08-21T04:12:01+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:02Z` | `2026-08-21T04:12:02+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:02Z` | `2026-08-21T04:12:02+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:02Z` | `2026-08-21T04:12:02+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:02Z` | `2026-08-21T04:12:02+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |
| `SES-0006394` | `2026-08-21T04:12:02Z` | `2026-08-21T04:12:02+00:00` | `UTC` | `/products/wms-pro` | page_view | 2 | 0% | $0.00 | YES (high_frequency_burst) |

**Session Result:** `SES-0006394`: hits=15, dur=2s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 10. `USR-FIX-10` — 1 session(s), 2 clean event(s)
> **Test Focus:** Security probe hitting `/.env` and `/wp-login.php`. Flagged `is_bot = 1`, `bot_reason = suspicious_path`.

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0006395` | `2026-08-21T05:00:00Z` | `2026-08-21T05:00:00+00:00` | `UTC` | `/.env` | page_view | 0 | 0% | $0.00 | YES (suspicious_path) |
| `SES-0006395` | `2026-08-21T05:00:04Z` | `2026-08-21T05:00:04+00:00` | `UTC` | `/wp-login.php` | page_view | 0 | 0% | $0.00 | YES (suspicious_path) |

**Session Result:** `SES-0006395`: hits=2, dur=4s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 11. `USR-FIX-11` — 1 session(s), 1 clean event(s)
> **Test Focus:** Injected duplicate `event_id = EVT-FIX-DUP-001` + dirty uppercase HTTP URL. Deduplicated to **1 event / 1 session**.

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0006396` | `2026-08-22T04:00:00Z` | `2026-08-22T12:00:00+08:00` | `Asia/Singapore` | `/products/wms-pro` | page_view | 2 | 74% | $0.00 | No |

**Session Result:** `SES-0006396`: hits=1, dur=0s, bounce=1, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 12. `ANON::CLI-FIX-12` — 1 session(s), 2 clean event(s)
> **Test Focus:** Missing `user_id` (fallback to `ANON::CLI-FIX-12`) + corrupt negative `page_load_ms = -250` cleaned to null.

| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0000219` | `2026-08-22T07:30:00Z` | `2026-08-22T16:30:00+09:00` | `Asia/Tokyo` | `/pricing` | page_view | 3 | 55% | $0.00 | No |
| `SES-0000219` | `2026-08-22T07:34:00Z` | `2026-08-22T16:34:00+09:00` | `Asia/Tokyo` | `/demo-booking` | page_view | 4 | 82% | $0.00 | No |

**Session Result:** `SES-0000219`: hits=2, dur=240s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 13. `USR-00307` — 9 session(s), 24 clean event(s)
| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0001152` | `2026-07-20T11:45:42Z` | `2026-07-20T17:15:42+05:30` | `Asia/Kolkata` | `/blog/inventory-guide` | page_view | 1 | 6% | $0.00 | No |
| `SES-0001153` | `2026-07-29T13:30:42Z` | `2026-07-29T19:00:42+05:30` | `Asia/Kolkata` | `/` | page_view | 1 | 70% | $0.00 | No |
| `SES-0001153` | `2026-07-29T13:35:45Z` | `2026-07-29T19:05:45+05:30` | `Asia/Kolkata` | `/products/wms-pro` | page_view | 2 | 92% | $0.00 | No |
| `SES-0001154` | `2026-08-05T11:27:05Z` | `2026-08-05T16:57:05+05:30` | `Asia/Kolkata` | `/blog/inventory-guide` | page_view | 1 | 69% | $0.00 | No |
| `SES-0001154` | `2026-08-05T11:33:30Z` | `2026-08-05T17:03:30+05:30` | `Asia/Kolkata` | `/products/wms-pro` | page_view | 2 | 68% | $0.00 | No |
| `SES-0001155` | `2026-08-13T09:53:19Z` | `2026-08-13T15:23:19+05:30` | `Asia/Kolkata` | `/` | page_view | 1 | 15% | $0.00 | No |
| `SES-0001156` | `2026-08-14T14:22:59Z` | `2026-08-14T19:52:59+05:30` | `Asia/Kolkata` | `/blog/inventory-guide` | page_view | 1 | 92% | $0.00 | No |
| `SES-0001156` | `2026-08-14T14:27:03Z` | `2026-08-14T19:57:03+05:30` | `Asia/Kolkata` | `/products/track-sensor` | page_view | 2 | 62% | $0.00 | No |
| `SES-0001157` | `2026-08-17T11:42:10Z` | `2026-08-17T17:12:10+05:30` | `Asia/Kolkata` | `/blog/inventory-guide` | page_view | 1 | 37% | $0.00 | No |
| `SES-0001157` | `2026-08-17T11:44:33Z` | `2026-08-17T17:14:33+05:30` | `Asia/Kolkata` | `/case-studies` | page_view | 2 | 74% | $0.00 | No |
| `SES-0001158` | `2026-09-08T08:18:14Z` | `2026-09-08T13:48:14+05:30` | `Asia/Kolkata` | `/blog/logistics-kpis` | page_view | 1 | 71% | $0.00 | No |
| `SES-0001158` | `2026-09-08T08:21:26Z` | `2026-09-08T13:51:26+05:30` | `Asia/Kolkata` | `/case-studies` | page_view | 2 | 82% | $0.00 | No |
| `SES-0001158` | `2026-09-08T08:22:41Z` | `2026-09-08T13:52:41+05:30` | `Asia/Kolkata` | `/products/track-sensor` | page_view | 2 | 42% | $0.00 | No |
| `SES-0001158` | `2026-09-08T08:28:30Z` | `2026-09-08T13:58:30+05:30` | `Asia/Kolkata` | `/products/barcode-kit` | page_view | 2 | 56% | $0.00 | No |
| `SES-0001158` | `2026-09-08T08:29:54Z` | `2026-09-08T13:59:54+05:30` | `Asia/Kolkata` | `/pricing` | page_view | 3 | 97% | $0.00 | No |
| `SES-0001158` | `2026-09-08T08:31:30Z` | `2026-09-08T14:01:30+05:30` | `Asia/Kolkata` | `/cart` | add_to_cart | 3 | 45% | $0.00 | No |
| `SES-0001158` | `2026-09-08T08:32:49Z` | `2026-09-08T14:02:49+05:30` | `Asia/Kolkata` | `/checkout` | begin_checkout | 4 | 70% | $0.00 | No |
| `SES-0001158` | `2026-09-08T08:38:41Z` | `2026-09-08T14:08:41+05:30` | `Asia/Kolkata` | `/order-confirmation` | purchase | 5 | 69% | $1499.00 | No |
| `SES-0001159` | `2026-09-12T04:41:21Z` | `2026-09-12T10:11:21+05:30` | `Asia/Kolkata` | `/` | page_view | 1 | 65% | $0.00 | No |
| `SES-0001159` | `2026-09-12T04:46:30Z` | `2026-09-12T10:16:30+05:30` | `Asia/Kolkata` | `/features` | page_view | 2 | 65% | $0.00 | No |
| `SES-0001159` | `2026-09-12T04:53:29Z` | `2026-09-12T10:23:29+05:30` | `Asia/Kolkata` | `/products/barcode-kit` | page_view | 2 | 80% | $0.00 | No |
| `SES-0001159` | `2026-09-12T04:56:18Z` | `2026-09-12T10:26:18+05:30` | `Asia/Kolkata` | `/cart` | add_to_cart | 3 | 73% | $0.00 | No |
| `SES-0001160` | `2026-09-27T15:54:04Z` | `2026-09-27T21:24:04+05:30` | `Asia/Kolkata` | `/` | page_view | 1 | 43% | $0.00 | No |
| `SES-0001160` | `2026-09-27T16:05:46Z` | `2026-09-27T21:35:46+05:30` | `Asia/Kolkata` | `/products/wms-pro` | page_view | 2 | 84% | $0.00 | No |

**Session Result:** `SES-0001152`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0001153`: hits=2, dur=303s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001154`: hits=2, dur=385s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001155`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0001156`: hits=2, dur=244s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001157`: hits=2, dur=143s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001158`: hits=8, dur=1227s, bounce=0, engaged=1, conv=1, rev=$1499.00, tz_shift=0; `SES-0001159`: hits=4, dur=897s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001160`: hits=2, dur=702s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 14. `USR-00350` — 9 session(s), 22 clean event(s)
| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0001295` | `2026-07-08T20:13:14Z` | `2026-07-08T16:13:14-04:00` | `America/New_York` | `/` | page_view | 1 | 65% | $0.00 | No |
| `SES-0001295` | `2026-07-08T20:16:37Z` | `2026-07-08T16:16:37-04:00` | `America/New_York` | `/case-studies` | page_view | 2 | 70% | $0.00 | No |
| `SES-0001296` | `2026-07-25T13:47:04Z` | `2026-07-25T09:47:04-04:00` | `America/New_York` | `/blog/inventory-guide` | page_view | 1 | 94% | $0.00 | No |
| `SES-0001297` | `2026-08-05T15:36:45Z` | `2026-08-05T11:36:45-04:00` | `America/New_York` | `/blog/logistics-kpis` | page_view | 1 | 33% | $0.00 | No |
| `SES-0001298` | `2026-09-01T16:02:56Z` | `2026-09-01T12:02:56-04:00` | `America/New_York` | `/blog/logistics-kpis` | page_view | 1 | 90% | $0.00 | No |
| `SES-0001298` | `2026-09-01T16:04:25Z` | `2026-09-01T12:04:25-04:00` | `America/New_York` | `/about` | page_view | 0 | 82% | $0.00 | No |
| `SES-0001299` | `2026-09-08T20:43:37Z` | `2026-09-08T16:43:37-04:00` | `America/New_York` | `/blog/logistics-kpis` | page_view | 1 | 67% | $0.00 | No |
| `SES-0001300` | `2026-09-09T15:33:40Z` | `2026-09-09T11:33:40-04:00` | `America/New_York` | `/` | page_view | 1 | 51% | $0.00 | No |
| `SES-0001300` | `2026-09-09T15:38:47Z` | `2026-09-09T11:38:47-04:00` | `America/New_York` | `/case-studies` | page_view | 2 | 72% | $0.00 | No |
| `SES-0001300` | `2026-09-09T15:45:07Z` | `2026-09-09T11:45:07-04:00` | `America/New_York` | `/products/track-sensor` | page_view | 2 | 79% | $0.00 | No |
| `SES-0001301` | `2026-09-12T15:17:18Z` | `2026-09-12T11:17:18-04:00` | `America/New_York` | `/blog/warehouse-automation` | page_view | 1 | 50% | $0.00 | No |
| `SES-0001301` | `2026-09-12T15:23:10Z` | `2026-09-12T11:23:10-04:00` | `America/New_York` | `/case-studies` | page_view | 2 | 65% | $0.00 | No |
| `SES-0001301` | `2026-09-12T15:24:25Z` | `2026-09-12T11:24:25-04:00` | `America/New_York` | `/pricing` | page_view | 3 | 95% | $0.00 | No |
| `SES-0001301` | `2026-09-12T15:31:25Z` | `2026-09-12T11:31:25-04:00` | `America/New_York` | `/cart` | add_to_cart | 3 | 88% | $0.00 | No |
| `SES-0001301` | `2026-09-12T15:32:47Z` | `2026-09-12T11:32:47-04:00` | `America/New_York` | `/checkout` | begin_checkout | 4 | 76% | $0.00 | No |
| `SES-0001302` | `2026-09-22T03:07:17Z` | `2026-09-21T23:07:17-04:00` | `America/New_York` | `/` | page_view | 1 | 93% | $0.00 | No |
| `SES-0001302` | `2026-09-22T03:08:59Z` | `2026-09-21T23:08:59-04:00` | `America/New_York` | `/case-studies` | page_view | 2 | 69% | $0.00 | No |
| `SES-0001302` | `2026-09-22T03:12:35Z` | `2026-09-21T23:12:35-04:00` | `America/New_York` | `/products/barcode-kit` | page_view | 2 | 40% | $0.00 | No |
| `SES-0001302` | `2026-09-22T03:14:27Z` | `2026-09-21T23:14:27-04:00` | `America/New_York` | `/pricing` | page_view | 3 | 93% | $0.00 | No |
| `SES-0001302` | `2026-09-22T03:16:29Z` | `2026-09-21T23:16:29-04:00` | `America/New_York` | `/checkout` | begin_checkout | 4 | 35% | $0.00 | No |
| `SES-0001302` | `2026-09-22T03:22:58Z` | `2026-09-21T23:22:58-04:00` | `America/New_York` | `/order-confirmation` | purchase | 5 | 96% | $420.00 | No |
| `SES-0001303` | `2026-09-23T17:33:31Z` | `2026-09-23T13:33:31-04:00` | `America/New_York` | `/blog/logistics-kpis` | page_view | 1 | 84% | $0.00 | No |

**Session Result:** `SES-0001295`: hits=2, dur=203s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001296`: hits=1, dur=0s, bounce=1, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001297`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0001298`: hits=2, dur=89s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001299`: hits=1, dur=0s, bounce=1, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001300`: hits=3, dur=687s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001301`: hits=5, dur=929s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001302`: hits=6, dur=941s, bounce=0, engaged=1, conv=1, rev=$420.00, tz_shift=1; `SES-0001303`: hits=1, dur=0s, bounce=1, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 15. `USR-00988` — 9 session(s), 27 clean event(s)
| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0003333` | `2026-07-09T09:29:00Z` | `2026-07-09T14:59:00+05:30` | `Asia/Kolkata` | `/` | page_view | 1 | 87% | $0.00 | No |
| `SES-0003333` | `2026-07-09T09:31:57Z` | `2026-07-09T15:01:57+05:30` | `Asia/Kolkata` | `/contact` | page_view | 0 | 93% | $0.00 | No |
| `SES-0003333` | `2026-07-09T09:35:09Z` | `2026-07-09T15:05:09+05:30` | `Asia/Kolkata` | `/about` | page_view | 0 | 49% | $0.00 | No |
| `SES-0003334` | `2026-08-04T04:42:09Z` | `2026-08-04T10:12:09+05:30` | `Asia/Kolkata` | `/landing/enterprise-supply` | page_view | 1 | 62% | $0.00 | No |
| `SES-0003334` | `2026-08-04T04:43:26Z` | `2026-08-04T10:13:26+05:30` | `Asia/Kolkata` | `/features` | page_view | 2 | 93% | $0.00 | No |
| `SES-0003334` | `2026-08-04T04:48:13Z` | `2026-08-04T10:18:13+05:30` | `Asia/Kolkata` | `/pricing` | page_view | 3 | 93% | $0.00 | No |
| `SES-0003334` | `2026-08-04T04:50:16Z` | `2026-08-04T10:20:16+05:30` | `Asia/Kolkata` | `/checkout` | begin_checkout | 4 | 55% | $0.00 | No |
| `SES-0003334` | `2026-08-04T04:52:03Z` | `2026-08-04T10:22:03+05:30` | `Asia/Kolkata` | `/order-confirmation` | purchase | 5 | 44% | $2499.00 | No |
| `SES-0003335` | `2026-08-19T06:44:00Z` | `2026-08-19T12:14:00+05:30` | `Asia/Kolkata` | `/blog/inventory-guide` | page_view | 1 | 62% | $0.00 | No |
| `SES-0003335` | `2026-08-19T06:47:44Z` | `2026-08-19T12:17:44+05:30` | `Asia/Kolkata` | `/products` | page_view | 2 | 51% | $0.00 | No |
| `SES-0003335` | `2026-08-19T06:53:05Z` | `2026-08-19T12:23:05+05:30` | `Asia/Kolkata` | `/request-quote` | page_view | 3 | 42% | $0.00 | No |
| `SES-0003335` | `2026-08-19T06:54:03Z` | `2026-08-19T12:24:03+05:30` | `Asia/Kolkata` | `/checkout` | begin_checkout | 4 | 61% | $0.00 | No |
| `SES-0003336` | `2026-08-20T08:30:09Z` | `2026-08-20T14:00:09+05:30` | `Asia/Kolkata` | `/landing/enterprise-supply` | page_view | 1 | 73% | $0.00 | No |
| `SES-0003336` | `2026-08-20T08:32:57Z` | `2026-08-20T14:02:57+05:30` | `Asia/Kolkata` | `/support` | page_view | 0 | 51% | $0.00 | No |
| `SES-0003336` | `2026-08-20T08:33:34Z` | `2026-08-20T14:03:34+05:30` | `Asia/Kolkata` | `/contact` | page_view | 0 | 65% | $0.00 | No |
| `SES-0003337` | `2026-08-22T04:37:02Z` | `2026-08-22T10:07:02+05:30` | `Asia/Kolkata` | `/blog/inventory-guide` | page_view | 1 | 35% | $0.00 | No |
| `SES-0003337` | `2026-08-22T04:41:23Z` | `2026-08-22T10:11:23+05:30` | `Asia/Kolkata` | `/products/wms-pro` | page_view | 2 | 53% | $0.00 | No |
| `SES-0003337` | `2026-08-22T04:46:04Z` | `2026-08-22T10:16:04+05:30` | `Asia/Kolkata` | `/pricing` | page_view | 3 | 67% | $0.00 | No |
| `SES-0003337` | `2026-08-22T04:47:11Z` | `2026-08-22T10:17:11+05:30` | `Asia/Kolkata` | `/cart` | add_to_cart | 3 | 93% | $0.00 | No |
| `SES-0003337` | `2026-08-22T04:52:02Z` | `2026-08-22T10:22:02+05:30` | `Asia/Kolkata` | `/checkout` | begin_checkout | 4 | 38% | $0.00 | No |
| `SES-0003337` | `2026-08-22T04:57:12Z` | `2026-08-22T10:27:12+05:30` | `Asia/Kolkata` | `/order-confirmation` | purchase | 5 | 37% | $499.00 | No |
| `SES-0003338` | `2026-09-04T00:45:39Z` | `2026-09-04T06:15:39+05:30` | `Asia/Kolkata` | `/landing/summer-promo` | page_view | 1 | 5% | $0.00 | No |
| `SES-0003339` | `2026-09-10T19:17:12Z` | `2026-09-11T00:47:12+05:30` | `Asia/Kolkata` | `/landing/enterprise-supply` | page_view | 1 | 38% | $0.00 | No |
| `SES-0003340` | `2026-09-11T07:18:29Z` | `2026-09-11T12:48:29+05:30` | `Asia/Kolkata` | `/blog/warehouse-automation` | page_view | 1 | 7% | $0.00 | No |
| `SES-0003341` | `2026-09-19T10:16:54Z` | `2026-09-19T15:46:54+05:30` | `Asia/Kolkata` | `/blog/logistics-kpis` | page_view | 1 | 50% | $0.00 | No |
| `SES-0003341` | `2026-09-19T10:23:33Z` | `2026-09-19T15:53:33+05:30` | `Asia/Kolkata` | `/products/demand-planner` | page_view | 2 | 42% | $0.00 | No |
| `SES-0003341` | `2026-09-19T10:26:41Z` | `2026-09-19T15:56:41+05:30` | `Asia/Kolkata` | `/products/barcode-kit` | page_view | 2 | 47% | $0.00 | No |

**Session Result:** `SES-0003333`: hits=3, dur=369s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0003334`: hits=5, dur=594s, bounce=0, engaged=1, conv=1, rev=$2499.00, tz_shift=0; `SES-0003335`: hits=4, dur=603s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0003336`: hits=3, dur=205s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0003337`: hits=6, dur=1210s, bounce=0, engaged=1, conv=1, rev=$499.00, tz_shift=0; `SES-0003338`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0003339`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=1; `SES-0003340`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0003341`: hits=3, dur=587s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 16. `USR-00450` — 8 session(s), 23 clean event(s)
| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0001603` | `2026-07-30T03:43:44Z` | `2026-07-30T09:13:44+05:30` | `Asia/Kolkata` | `/` | page_view | 1 | 7% | $0.00 | No |
| `SES-0001604` | `2026-08-01T05:37:20Z` | `2026-08-01T11:07:20+05:30` | `Asia/Kolkata` | `/blog/warehouse-automation` | page_view | 1 | 82% | $0.00 | No |
| `SES-0001604` | `2026-08-01T05:38:08Z` | `2026-08-01T11:08:08+05:30` | `Asia/Kolkata` | `/products/wms-pro` | page_view | 2 | 87% | $0.00 | No |
| `SES-0001604` | `2026-08-01T05:45:06Z` | `2026-08-01T11:15:06+05:30` | `Asia/Kolkata` | `/cart` | add_to_cart | 3 | 82% | $0.00 | No |
| `SES-0001604` | `2026-08-01T05:47:07Z` | `2026-08-01T11:17:07+05:30` | `Asia/Kolkata` | `/checkout` | begin_checkout | 4 | 78% | $0.00 | No |
| `SES-0001604` | `2026-08-01T05:51:54Z` | `2026-08-01T11:21:54+05:30` | `Asia/Kolkata` | `/order-confirmation` | purchase | 5 | 43% | $189.00 | No |
| `SES-0001605` | `2026-08-18T07:07:20Z` | `2026-08-18T12:37:20+05:30` | `Asia/Kolkata` | `/` | page_view | 1 | 38% | $0.00 | No |
| `SES-0001605` | `2026-08-18T07:12:57Z` | `2026-08-18T12:42:57+05:30` | `Asia/Kolkata` | `/products/track-sensor` | page_view | 2 | 91% | $0.00 | No |
| `SES-0001606` | `2026-09-05T16:46:48Z` | `2026-09-05T22:16:48+05:30` | `Asia/Kolkata` | `/blog/logistics-kpis` | page_view | 1 | 93% | $0.00 | No |
| `SES-0001606` | `2026-09-05T16:53:01Z` | `2026-09-05T22:23:01+05:30` | `Asia/Kolkata` | `/products/wms-pro` | page_view | 2 | 83% | $0.00 | No |
| `SES-0001606` | `2026-09-05T16:54:57Z` | `2026-09-05T22:24:57+05:30` | `Asia/Kolkata` | `/products/barcode-kit` | page_view | 2 | 89% | $0.00 | No |
| `SES-0001607` | `2026-09-07T09:28:24Z` | `2026-09-07T14:58:24+05:30` | `Asia/Kolkata` | `/landing/summer-promo` | page_view | 1 | 91% | $0.00 | No |
| `SES-0001607` | `2026-09-07T09:31:20Z` | `2026-09-07T15:01:20+05:30` | `Asia/Kolkata` | `/features` | page_view | 2 | 62% | $0.00 | No |
| `SES-0001607` | `2026-09-07T09:32:43Z` | `2026-09-07T15:02:43+05:30` | `Asia/Kolkata` | `/cart` | add_to_cart | 3 | 59% | $0.00 | No |
| `SES-0001608` | `2026-09-14T03:57:02Z` | `2026-09-14T09:27:02+05:30` | `Asia/Kolkata` | `/landing/summer-promo` | page_view | 1 | 48% | $0.00 | No |
| `SES-0001608` | `2026-09-14T04:01:06Z` | `2026-09-14T09:31:06+05:30` | `Asia/Kolkata` | `/products/barcode-kit` | page_view | 2 | 38% | $0.00 | No |
| `SES-0001608` | `2026-09-14T04:03:48Z` | `2026-09-14T09:33:48+05:30` | `Asia/Kolkata` | `/pricing` | page_view | 3 | 84% | $0.00 | No |
| `SES-0001608` | `2026-09-14T04:07:55Z` | `2026-09-14T09:37:55+05:30` | `Asia/Kolkata` | `/checkout` | begin_checkout | 4 | 36% | $0.00 | No |
| `SES-0001609` | `2026-09-24T13:56:27Z` | `2026-09-24T19:26:27+05:30` | `Asia/Kolkata` | `/blog/warehouse-automation` | page_view | 1 | 73% | $0.00 | No |
| `SES-0001609` | `2026-09-24T14:00:22Z` | `2026-09-24T19:30:22+05:30` | `Asia/Kolkata` | `/case-studies` | page_view | 2 | 58% | $0.00 | No |
| `SES-0001609` | `2026-09-24T14:05:14Z` | `2026-09-24T19:35:14+05:30` | `Asia/Kolkata` | `/features` | page_view | 2 | 80% | $0.00 | No |
| `SES-0001609` | `2026-09-24T14:07:27Z` | `2026-09-24T19:37:27+05:30` | `Asia/Kolkata` | `/pricing` | page_view | 3 | 52% | $0.00 | No |
| `SES-0001610` | `2026-09-27T05:20:03Z` | `2026-09-27T10:50:03+05:30` | `Asia/Kolkata` | `/` | page_view | 1 | 18% | $0.00 | No |

**Session Result:** `SES-0001603`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0001604`: hits=5, dur=874s, bounce=0, engaged=1, conv=1, rev=$189.00, tz_shift=0; `SES-0001605`: hits=2, dur=337s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001606`: hits=3, dur=489s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001607`: hits=3, dur=259s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001608`: hits=4, dur=653s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001609`: hits=4, dur=660s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001610`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0

### 17. `USR-00525` — 8 session(s), 23 clean event(s)
| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0001856` | `2026-07-05T21:58:22Z` | `2026-07-05T17:58:22-04:00` | `America/New_York` | `/landing/enterprise-supply` | page_view | 1 | 17% | $0.00 | No |
| `SES-0001857` | `2026-07-21T16:01:34Z` | `2026-07-21T12:01:34-04:00` | `America/New_York` | `/` | page_view | 1 | 85% | $0.00 | No |
| `SES-0001857` | `2026-07-21T16:02:46Z` | `2026-07-21T12:02:46-04:00` | `America/New_York` | `/products/track-sensor` | page_view | 2 | 59% | $0.00 | No |
| `SES-0001857` | `2026-07-21T16:06:33Z` | `2026-07-21T12:06:33-04:00` | `America/New_York` | `/features` | page_view | 2 | 86% | $0.00 | No |
| `SES-0001857` | `2026-07-21T16:10:50Z` | `2026-07-21T12:10:50-04:00` | `America/New_York` | `/cart` | add_to_cart | 3 | 80% | $0.00 | No |
| `SES-0001858` | `2026-08-14T15:27:30Z` | `2026-08-14T11:27:30-04:00` | `America/New_York` | `/landing/summer-promo` | page_view | 1 | 37% | $0.00 | No |
| `SES-0001858` | `2026-08-14T15:32:04Z` | `2026-08-14T11:32:04-04:00` | `America/New_York` | `/products` | page_view | 2 | 54% | $0.00 | No |
| `SES-0001858` | `2026-08-14T15:37:59Z` | `2026-08-14T11:37:59-04:00` | `America/New_York` | `/pricing` | page_view | 3 | 76% | $0.00 | No |
| `SES-0001858` | `2026-08-14T15:43:40Z` | `2026-08-14T11:43:40-04:00` | `America/New_York` | `/thank-you` | generate_lead | 5 | 100% | $0.00 | No |
| `SES-0001859` | `2026-09-01T22:39:39Z` | `2026-09-01T18:39:39-04:00` | `America/New_York` | `/` | page_view | 1 | 80% | $0.00 | No |
| `SES-0001859` | `2026-09-01T22:42:56Z` | `2026-09-01T18:42:56-04:00` | `America/New_York` | `/about` | page_view | 0 | 57% | $0.00 | No |
| `SES-0001860` | `2026-09-07T13:19:09Z` | `2026-09-07T09:19:09-04:00` | `America/New_York` | `/` | page_view | 1 | 75% | $0.00 | No |
| `SES-0001860` | `2026-09-07T13:22:28Z` | `2026-09-07T09:22:28-04:00` | `America/New_York` | `/case-studies` | page_view | 2 | 99% | $0.00 | No |
| `SES-0001860` | `2026-09-07T13:27:42Z` | `2026-09-07T09:27:42-04:00` | `America/New_York` | `/pricing` | page_view | 3 | 71% | $0.00 | No |
| `SES-0001860` | `2026-09-07T13:30:53Z` | `2026-09-07T09:30:53-04:00` | `America/New_York` | `/cart` | add_to_cart | 3 | 38% | $0.00 | No |
| `SES-0001861` | `2026-09-15T18:38:24Z` | `2026-09-15T14:38:24-04:00` | `America/New_York` | `/landing/enterprise-supply` | page_view | 1 | 97% | $0.00 | No |
| `SES-0001861` | `2026-09-15T18:43:58Z` | `2026-09-15T14:43:58-04:00` | `America/New_York` | `/products/demand-planner` | page_view | 2 | 49% | $0.00 | No |
| `SES-0001861` | `2026-09-15T18:45:12Z` | `2026-09-15T14:45:12-04:00` | `America/New_York` | `/case-studies` | page_view | 2 | 93% | $0.00 | No |
| `SES-0001861` | `2026-09-15T18:49:20Z` | `2026-09-15T14:49:20-04:00` | `America/New_York` | `/cart` | add_to_cart | 3 | 82% | $0.00 | No |
| `SES-0001862` | `2026-09-21T01:53:02Z` | `2026-09-20T21:53:02-04:00` | `America/New_York` | `/blog/warehouse-automation` | page_view | 1 | 100% | $0.00 | No |
| `SES-0001862` | `2026-09-21T01:59:34Z` | `2026-09-20T21:59:34-04:00` | `America/New_York` | `/features` | page_view | 2 | 63% | $0.00 | No |
| `SES-0001863` | `2026-09-23T11:41:53Z` | `2026-09-23T07:41:53-04:00` | `America/New_York` | `/blog/inventory-guide` | page_view | 1 | 52% | $0.00 | No |
| `SES-0001863` | `2026-09-23T11:42:50Z` | `2026-09-23T07:42:50-04:00` | `America/New_York` | `/products` | page_view | 2 | 99% | $0.00 | No |

**Session Result:** `SES-0001856`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0001857`: hits=4, dur=556s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001858`: hits=4, dur=970s, bounce=0, engaged=1, conv=1, rev=$0.00, tz_shift=0; `SES-0001859`: hits=2, dur=197s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001860`: hits=4, dur=704s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001861`: hits=4, dur=656s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0001862`: hits=2, dur=392s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=1; `SES-0001863`: hits=2, dur=57s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 18. `USR-00802` — 8 session(s), 15 clean event(s)
| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0002742` | `2026-07-19T19:25:30Z` | `2026-07-19T12:25:30-07:00` | `America/Los_Angeles` | `/landing/enterprise-supply` | page_view | 1 | 60% | $0.00 | No |
| `SES-0002743` | `2026-08-03T18:27:39Z` | `2026-08-03T11:27:39-07:00` | `America/Los_Angeles` | `/blog/logistics-kpis` | page_view | 1 | 60% | $0.00 | No |
| `SES-0002743` | `2026-08-03T18:29:22Z` | `2026-08-03T11:29:22-07:00` | `America/Los_Angeles` | `/products/demand-planner` | page_view | 2 | 82% | $0.00 | No |
| `SES-0002743` | `2026-08-03T18:33:34Z` | `2026-08-03T11:33:34-07:00` | `America/Los_Angeles` | `/request-quote` | page_view | 3 | 72% | $0.00 | No |
| `SES-0002744` | `2026-08-05T00:26:17Z` | `2026-08-04T17:26:17-07:00` | `America/Los_Angeles` | `/blog/logistics-kpis` | page_view | 1 | 5% | $0.00 | No |
| `SES-0002745` | `2026-08-24T20:31:07Z` | `2026-08-24T13:31:07-07:00` | `America/Los_Angeles` | `/landing/enterprise-supply` | page_view | 1 | 91% | $0.00 | No |
| `SES-0002745` | `2026-08-24T20:33:05Z` | `2026-08-24T13:33:05-07:00` | `America/Los_Angeles` | `/case-studies` | page_view | 2 | 93% | $0.00 | No |
| `SES-0002746` | `2026-09-01T18:20:53Z` | `2026-09-01T11:20:53-07:00` | `America/Los_Angeles` | `/blog/warehouse-automation` | page_view | 1 | 60% | $0.00 | No |
| `SES-0002746` | `2026-09-01T18:23:08Z` | `2026-09-01T11:23:08-07:00` | `America/Los_Angeles` | `/products/wms-pro` | page_view | 2 | 62% | $0.00 | No |
| `SES-0002746` | `2026-09-01T18:24:50Z` | `2026-09-01T11:24:50-07:00` | `America/Los_Angeles` | `/pricing` | page_view | 3 | 77% | $0.00 | No |
| `SES-0002746` | `2026-09-01T18:31:29Z` | `2026-09-01T11:31:29-07:00` | `America/Los_Angeles` | `/demo-booking` | begin_checkout | 4 | 50% | $0.00 | No |
| `SES-0002746` | `2026-09-01T18:33:10Z` | `2026-09-01T11:33:10-07:00` | `America/Los_Angeles` | `/thank-you` | generate_lead | 5 | 87% | $0.00 | No |
| `SES-0002747` | `2026-09-04T18:24:39Z` | `2026-09-04T11:24:39-07:00` | `America/Los_Angeles` | `/blog/warehouse-automation` | page_view | 1 | 26% | $0.00 | No |
| `SES-0002748` | `2026-09-11T18:58:23Z` | `2026-09-11T11:58:23-07:00` | `America/Los_Angeles` | `/` | page_view | 1 | 94% | $0.00 | No |
| `SES-0002749` | `2026-09-14T22:07:05Z` | `2026-09-14T15:07:05-07:00` | `America/Los_Angeles` | `/landing/enterprise-supply` | page_view | 1 | 11% | $0.00 | No |

**Session Result:** `SES-0002742`: hits=1, dur=0s, bounce=1, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0002743`: hits=3, dur=355s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0002744`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=1; `SES-0002745`: hits=2, dur=118s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0002746`: hits=5, dur=737s, bounce=0, engaged=1, conv=1, rev=$0.00, tz_shift=0; `SES-0002747`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0002748`: hits=1, dur=0s, bounce=1, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0002749`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0

### 19. `USR-00824` — 8 session(s), 25 clean event(s)
| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0002808` | `2026-07-01T22:09:38Z` | `2026-07-02T07:09:38+09:00` | `Asia/Tokyo` | `/blog/logistics-kpis` | page_view | 1 | 34% | $0.00 | No |
| `SES-0002809` | `2026-08-11T08:21:46Z` | `2026-08-11T17:21:46+09:00` | `Asia/Tokyo` | `/landing/summer-promo` | page_view | 1 | 42% | $0.00 | No |
| `SES-0002809` | `2026-08-11T08:25:00Z` | `2026-08-11T17:25:00+09:00` | `Asia/Tokyo` | `/products/demand-planner` | page_view | 2 | 67% | $0.00 | No |
| `SES-0002809` | `2026-08-11T08:26:33Z` | `2026-08-11T17:26:33+09:00` | `Asia/Tokyo` | `/products/barcode-kit` | page_view | 2 | 53% | $0.00 | No |
| `SES-0002810` | `2026-09-12T21:57:58Z` | `2026-09-13T06:57:58+09:00` | `Asia/Tokyo` | `/landing/enterprise-supply` | page_view | 1 | 96% | $0.00 | No |
| `SES-0002810` | `2026-09-12T21:58:30Z` | `2026-09-13T06:58:30+09:00` | `Asia/Tokyo` | `/products/track-sensor` | page_view | 2 | 78% | $0.00 | No |
| `SES-0002810` | `2026-09-12T22:03:00Z` | `2026-09-13T07:03:00+09:00` | `Asia/Tokyo` | `/products` | page_view | 2 | 82% | $0.00 | No |
| `SES-0002811` | `2026-09-17T00:41:19Z` | `2026-09-17T09:41:19+09:00` | `Asia/Tokyo` | `/blog/warehouse-automation` | page_view | 1 | 86% | $0.00 | No |
| `SES-0002811` | `2026-09-17T00:46:36Z` | `2026-09-17T09:46:36+09:00` | `Asia/Tokyo` | `/features` | page_view | 2 | 66% | $0.00 | No |
| `SES-0002811` | `2026-09-17T00:49:04Z` | `2026-09-17T09:49:04+09:00` | `Asia/Tokyo` | `/products/barcode-kit` | page_view | 2 | 98% | $0.00 | No |
| `SES-0002811` | `2026-09-17T00:55:26Z` | `2026-09-17T09:55:26+09:00` | `Asia/Tokyo` | `/request-quote` | page_view | 3 | 49% | $0.00 | No |
| `SES-0002811` | `2026-09-17T00:55:54Z` | `2026-09-17T09:55:54+09:00` | `Asia/Tokyo` | `/demo-booking` | begin_checkout | 4 | 59% | $0.00 | No |
| `SES-0002811` | `2026-09-17T01:00:15Z` | `2026-09-17T10:00:15+09:00` | `Asia/Tokyo` | `/thank-you` | generate_lead | 5 | 87% | $0.00 | No |
| `SES-0002812` | `2026-09-19T13:00:10Z` | `2026-09-19T22:00:10+09:00` | `Asia/Tokyo` | `/` | page_view | 1 | 33% | $0.00 | No |
| `SES-0002813` | `2026-09-20T21:32:01Z` | `2026-09-21T06:32:01+09:00` | `Asia/Tokyo` | `/blog/logistics-kpis` | page_view | 1 | 91% | $0.00 | No |
| `SES-0002813` | `2026-09-20T21:33:32Z` | `2026-09-21T06:33:32+09:00` | `Asia/Tokyo` | `/products/track-sensor` | page_view | 2 | 46% | $0.00 | No |
| `SES-0002813` | `2026-09-20T21:35:04Z` | `2026-09-21T06:35:04+09:00` | `Asia/Tokyo` | `/products/barcode-kit` | page_view | 2 | 48% | $0.00 | No |
| `SES-0002813` | `2026-09-20T21:41:15Z` | `2026-09-21T06:41:15+09:00` | `Asia/Tokyo` | `/cart` | add_to_cart | 3 | 39% | $0.00 | No |
| `SES-0002813` | `2026-09-20T21:45:07Z` | `2026-09-21T06:45:07+09:00` | `Asia/Tokyo` | `/checkout` | begin_checkout | 4 | 38% | $0.00 | No |
| `SES-0002813` | `2026-09-20T21:49:15Z` | `2026-09-21T06:49:15+09:00` | `Asia/Tokyo` | `/order-confirmation` | purchase | 5 | 87% | $999.00 | No |
| `SES-0002814` | `2026-09-26T01:56:30Z` | `2026-09-26T10:56:30+09:00` | `Asia/Tokyo` | `/landing/enterprise-supply` | page_view | 1 | 40% | $0.00 | No |
| `SES-0002814` | `2026-09-26T02:01:55Z` | `2026-09-26T11:01:55+09:00` | `Asia/Tokyo` | `/products/demand-planner` | page_view | 2 | 43% | $0.00 | No |
| `SES-0002814` | `2026-09-26T02:05:47Z` | `2026-09-26T11:05:47+09:00` | `Asia/Tokyo` | `/request-quote` | page_view | 3 | 79% | $0.00 | No |
| `SES-0002815` | `2026-09-26T06:01:40Z` | `2026-09-26T15:01:40+09:00` | `Asia/Tokyo` | `/blog/warehouse-automation` | page_view | 1 | 75% | $0.00 | No |
| `SES-0002815` | `2026-09-26T06:06:57Z` | `2026-09-26T15:06:57+09:00` | `Asia/Tokyo` | `/products/barcode-kit` | page_view | 2 | 95% | $0.00 | No |

**Session Result:** `SES-0002808`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=1; `SES-0002809`: hits=3, dur=287s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0002810`: hits=3, dur=302s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=1; `SES-0002811`: hits=6, dur=1136s, bounce=0, engaged=1, conv=1, rev=$0.00, tz_shift=0; `SES-0002812`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0002813`: hits=6, dur=1034s, bounce=0, engaged=1, conv=1, rev=$999.00, tz_shift=1; `SES-0002814`: hits=3, dur=557s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0002815`: hits=2, dur=317s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0

### 20. `USR-00923` — 8 session(s), 18 clean event(s)
| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |
|---|---|---|---|---|---|---:|---:|---:|---|
| `SES-0003126` | `2026-06-30T19:23:33Z` | `2026-07-01T00:53:33+05:30` | `Asia/Kolkata` | `/landing/summer-promo` | page_view | 1 | 91% | $0.00 | No |
| `SES-0003126` | `2026-06-30T19:30:23Z` | `2026-07-01T01:00:23+05:30` | `Asia/Kolkata` | `/products/wms-pro` | page_view | 2 | 70% | $0.00 | No |
| `SES-0003126` | `2026-06-30T19:34:02Z` | `2026-07-01T01:04:02+05:30` | `Asia/Kolkata` | `/products` | page_view | 2 | 96% | $0.00 | No |
| `SES-0003127` | `2026-07-17T07:10:15Z` | `2026-07-17T12:40:15+05:30` | `Asia/Kolkata` | `/landing/summer-promo` | page_view | 1 | 7% | $0.00 | No |
| `SES-0003128` | `2026-07-29T13:39:05Z` | `2026-07-29T19:09:05+05:30` | `Asia/Kolkata` | `/landing/summer-promo` | page_view | 1 | 62% | $0.00 | No |
| `SES-0003128` | `2026-07-29T13:42:49Z` | `2026-07-29T19:12:49+05:30` | `Asia/Kolkata` | `/products` | page_view | 2 | 57% | $0.00 | No |
| `SES-0003128` | `2026-07-29T13:46:45Z` | `2026-07-29T19:16:45+05:30` | `Asia/Kolkata` | `/pricing` | page_view | 3 | 100% | $0.00 | No |
| `SES-0003128` | `2026-07-29T13:47:19Z` | `2026-07-29T19:17:19+05:30` | `Asia/Kolkata` | `/demo-booking` | begin_checkout | 4 | 41% | $0.00 | No |
| `SES-0003128` | `2026-07-29T13:53:20Z` | `2026-07-29T19:23:20+05:30` | `Asia/Kolkata` | `/thank-you` | generate_lead | 5 | 66% | $0.00 | No |
| `SES-0003129` | `2026-08-04T04:39:34Z` | `2026-08-04T10:09:34+05:30` | `Asia/Kolkata` | `/` | page_view | 1 | 8% | $0.00 | No |
| `SES-0003130` | `2026-08-11T12:38:44Z` | `2026-08-11T18:08:44+05:30` | `Asia/Kolkata` | `/blog/logistics-kpis` | page_view | 1 | 38% | $0.00 | No |
| `SES-0003131` | `2026-08-13T04:16:34Z` | `2026-08-13T09:46:34+05:30` | `Asia/Kolkata` | `/blog/inventory-guide` | page_view | 1 | 47% | $0.00 | No |
| `SES-0003131` | `2026-08-13T04:18:57Z` | `2026-08-13T09:48:57+05:30` | `Asia/Kolkata` | `/products/barcode-kit` | page_view | 2 | 55% | $0.00 | No |
| `SES-0003131` | `2026-08-13T04:19:40Z` | `2026-08-13T09:49:40+05:30` | `Asia/Kolkata` | `/cart` | add_to_cart | 3 | 60% | $0.00 | No |
| `SES-0003132` | `2026-08-15T12:23:19Z` | `2026-08-15T17:53:19+05:30` | `Asia/Kolkata` | `/` | page_view | 1 | 22% | $0.00 | No |
| `SES-0003133` | `2026-09-13T07:09:30Z` | `2026-09-13T12:39:30+05:30` | `Asia/Kolkata` | `/blog/inventory-guide` | page_view | 1 | 51% | $0.00 | No |
| `SES-0003133` | `2026-09-13T07:13:59Z` | `2026-09-13T12:43:59+05:30` | `Asia/Kolkata` | `/about` | page_view | 0 | 35% | $0.00 | No |
| `SES-0003133` | `2026-09-13T07:18:38Z` | `2026-09-13T12:48:38+05:30` | `Asia/Kolkata` | `/docs/api` | page_view | 0 | 62% | $0.00 | No |

**Session Result:** `SES-0003126`: hits=3, dur=629s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=1; `SES-0003127`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0003128`: hits=5, dur=855s, bounce=0, engaged=1, conv=1, rev=$0.00, tz_shift=0; `SES-0003129`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0003130`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0003131`: hits=3, dur=186s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0; `SES-0003132`: hits=1, dur=0s, bounce=1, engaged=0, conv=0, rev=$0.00, tz_shift=0; `SES-0003133`: hits=3, dur=548s, bounce=0, engaged=1, conv=0, rev=$0.00, tz_shift=0
