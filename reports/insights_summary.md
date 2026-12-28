# Executive Insights Summary — Website Traffic & User Behaviour Analysis

**Analysis Period:** `2026-06-30` to `2026-09-29` (Q3 2026, 90 days)  
**Website:** NovaCart Supply (`www.novacart.example`)

## Headline KPIs (Human Traffic Only)

| KPI | Value | Benchmark / Context |
|---|---:|---|
| **Human Sessions** | 5,973 | 423 bot sessions filtered (6.61%) |
| **Unique Human Visitors** | 2,541 | 2.35 sessions/visitor |
| **Human Page Hits / Events** | 13,135 | 2.20 pages/session |
| **Bounce Rate (Classic)** | 51.38% | Naive w/ bots: 48.95% |
| **Avg. Session Duration** | 4m 31s | Across all human sessions |
| **Conversion Rate** | 5.76% | Naive w/ bots: 5.38% |
| **Total Revenue** | $267,624.00 | Avg. Order Value: $1,021.47 |

## Key Findings

### 1. Bot Traffic Materially Distorts Unfiltered Analytics
- Automated crawlers, high-frequency burst scrapers, and security probes (`/.env`, `/wp-login.php`) accounted for **16.11% of all clean events** (`2,522` hits) and **6.61% of sessions**.
- Excluding bots changes measured conversion rate from **5.38% → 5.76%** and keeps bounce rate accurate at **51.38%**.

### 2. Channel Performance: Volume vs. Efficiency

| Channel | Sessions | Share | Bounce Rate | Conversions | Conv. Rate | Revenue |
|---|---:|---:|---:|---:|---:|---:|
| Organic Search | 1,811 | 30.3% | 54.2% | 91 | 5.02% | $68,378.00 |
| Paid Search | 1,142 | 19.1% | 49.8% | 78 | 6.83% | $69,127.00 |
| Direct | 988 | 16.5% | 48.3% | 65 | 6.58% | $49,751.00 |
| Paid Social | 632 | 10.6% | 58.5% | 24 | 3.80% | $21,486.00 |
| Referral | 516 | 8.6% | 44.6% | 42 | 8.14% | $34,876.00 |
| Email | 490 | 8.2% | 42.0% | 40 | 8.16% | $22,729.00 |
| Organic Social | 394 | 6.6% | 59.9% | 4 | 1.02% | $1,277.00 |

- **Highest-converting channel:** **Email** at **8.16%** conversion rate.
- **Highest-bounce channel:** **Organic Social** at **59.9%** bounce rate.

### 3. Mobile Experience Gap Hurts Bounce & Conversion
- **Desktop:** `3,351` sessions | Bounce: **44.4%** | Conv. Rate: **8.24%** | Avg. Load: **1017 ms**
- **Mobile:** `2,190` sessions | Bounce: **61.3%** | Conv. Rate: **2.33%** | Avg. Load: **1499 ms**
- Mobile pages load **482 ms slower**, driving a **+16.8 pp higher bounce rate** and converting at less than **0.28x** the Desktop rate.

### 4. Conversion Funnel & Drop-Off Hotspots

| Funnel Transition | Entering | Advancing | Drop-Off Rate |
|---|---:|---:|---:|
| Landing → Product View | 5,973 | 2,471 | **58.6%** |
| Product View → Pricing/Cart | 2,471 | 1,447 | **41.4%** |
| Pricing/Cart → Checkout Start | 1,447 | 653 | **54.9%** |
| Checkout Start → Conversion | 653 | 344 | **47.3%** |

- **Largest relative drop-off:** **Landing → Product View** loses **58.6%** of visitors (3,502 sessions).

### 5. Landing Page Bounce & Blog Content Nuance

| Landing Page | Sessions | Bounce Rate | Conversions |
|---|---:|---:|---:|
| `/` | 1,738 | 43.8% | 106 |
| `/blog/inventory-guide` | 922 | 60.7% | 46 |
| `/blog/logistics-kpis` | 887 | 60.4% | 43 |
| `/landing/summer-promo` | 823 | 40.7% | 47 |
| `/blog/warehouse-automation` | 812 | 59.4% | 51 |
| `/landing/enterprise-supply` | 618 | 41.7% | 42 |
- Note: **653** of `3,069` single-page exits achieved `>= 60%` scroll depth — mostly blog readers who got their answer and left cleanly.

### 6. Timezone-Aware Peak Windows
- **Visitor Local Time Peak Hours:** 11:00 (512), 10:00 (499), 09:00 (436) (clear B2B business-hours demand).
- **UTC Peak Hours:** 15:00 (311), 05:00 (298), 13:00 (288) (flattened across global timezones).
- `1,457` events shift calendar dates between local time and UTC, confirming UTC normalisation + local-hour retention is essential for accurate campaign timing.

### 7. Returning vs. New Visitors
- **New Visitors:** `2,541` sessions (`5.51%` conv. rate) vs. **Returning Visitors:** `3,432` sessions (`5.94%` conv. rate).

## Prioritised Actionable Recommendations

1. **Cut Mobile Load Time Below 1.0s (High Impact):** Compress hero imagery, defer non-critical scripts, and pre-load product assets. Bridging even half of the mobile-vs-desktop conversion gap can meaningfully expand Q4 pipeline.
2. **Add Contextual CTAs on High-Traffic Blog Posts (High Impact):** Place inline product cards and sticky lead-magnet CTAs on `/blog/inventory-guide`, `/blog/logistics-kpis`, and `/blog/warehouse-automation` where readers scroll past 60%.
3. **Scale High-Intent Channels (`Email`, `Referral`, `Paid Search`) (Medium-High Impact):** Reallocate marginal spend away from high-bounce social placements toward cart-abandonment email sequences, G2 referrals, and high-intent brand/WMS keywords.
4. **Streamline Pricing → Checkout Friction (High Impact):** Introduce transparent tier comparison, guest checkout, and exit-intent quote capture on `/pricing` and `/cart`.
5. **Schedule Campaigns in Visitor Local Time (Medium Impact):** Trigger email sends and ad bids around **09:00–11:00 local time** rather than a single global UTC blast.
6. **Harden Bot & Probe Defences (Operational Hygiene):** Keep automated bot filters enabled in all BI views and rate-limit/WAF-block `/wp-login.php`, `/.env`, and burst scrapers.
