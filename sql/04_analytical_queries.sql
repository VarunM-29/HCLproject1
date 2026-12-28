-- =============================================================================
-- Project 28: Website Traffic and User Behaviour Analysis
-- Script    : 04_analytical_queries.sql
-- Target    : Oracle Database 19c / 21c / 23c
-- Purpose   : Production analytical SQL suite covering trends, bounce rates,
--             multi-step conversion funnel, top pages, channel attribution,
--             UTC vs. local-time heatmaps, new vs. returning, and bot audits.
-- =============================================================================

-- Q1: Daily Traffic Trend with 7-Day Rolling Moving Average (Human Only)
SELECT
    d.full_date,
    d.day_of_week_name,
    COUNT(fs.session_id) AS sessions,
    COUNT(DISTINCT fs.user_key) AS unique_visitors,
    SUM(fs.event_count) AS pageviews,
    ROUND(100.0 * SUM(fs.is_bounce) / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    ROUND(100.0 * SUM(fs.is_converted) / NULLIF(COUNT(*), 0), 2) AS conv_rate_pct,
    SUM(fs.revenue_usd) AS revenue_usd,
    ROUND(AVG(COUNT(fs.session_id)) OVER (
        ORDER BY d.full_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 1) AS sessions_7d_ma
FROM fact_sessions fs
JOIN dim_date d ON fs.date_key_utc = d.date_key
WHERE fs.is_bot = 0
GROUP BY d.full_date, d.day_of_week_name
ORDER BY d.full_date;

-- Q2: Conversion Funnel with Step-to-Step Conversion & Drop-Off Rates
WITH funnel_counts AS (
    SELECT
        COUNT(*)                  AS s1_landing,
        SUM(reached_product)      AS s2_product,
        SUM(reached_pricing_cart) AS s3_pricing_cart,
        SUM(reached_checkout)     AS s4_checkout,
        SUM(is_converted)         AS s5_converted
    FROM fact_sessions
    WHERE is_bot = 0
),
unpivoted AS (
    SELECT 1 AS step_no, '1. Landing / Session Start' AS stage, s1_landing AS sessions FROM funnel_counts
    UNION ALL SELECT 2, '2. Product / Content View', s2_product FROM funnel_counts
    UNION ALL SELECT 3, '3. Pricing / Cart',         s3_pricing_cart FROM funnel_counts
    UNION ALL SELECT 4, '4. Checkout / Demo Start',  s4_checkout FROM funnel_counts
    UNION ALL SELECT 5, '5. Conversion',             s5_converted FROM funnel_counts
)
SELECT
    step_no,
    stage,
    sessions,
    LAG(sessions) OVER (ORDER BY step_no) AS prev_stage_sessions,
    ROUND(100.0 * sessions / NULLIF(FIRST_VALUE(sessions) OVER (ORDER BY step_no), 0), 2) AS pct_of_top_of_funnel,
    ROUND(100.0 * sessions / NULLIF(LAG(sessions) OVER (ORDER BY step_no), 0), 2) AS step_retention_pct,
    ROUND(100.0 * (LAG(sessions) OVER (ORDER BY step_no) - sessions)
          / NULLIF(LAG(sessions) OVER (ORDER BY step_no), 0), 2) AS step_drop_off_pct
FROM unpivoted
ORDER BY step_no;

-- Q3: Bounce Rate & Conversion by Channel / Source / Medium / Campaign
SELECT
    ts.channel,
    ts.utm_source,
    ts.utm_medium,
    ts.utm_campaign,
    COUNT(*) AS sessions,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS traffic_share_pct,
    SUM(fs.is_bounce) AS bounces,
    ROUND(100.0 * SUM(fs.is_bounce) / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    ROUND(100.0 * SUM(fs.is_engaged_session) / NULLIF(COUNT(*), 0), 2) AS engaged_rate_pct,
    ROUND(AVG(fs.session_duration_sec), 1) AS avg_duration_sec,
    SUM(fs.is_converted) AS conversions,
    ROUND(100.0 * SUM(fs.is_converted) / NULLIF(COUNT(*), 0), 2) AS conv_rate_pct,
    SUM(fs.revenue_usd) AS revenue_usd,
    DENSE_RANK() OVER (ORDER BY SUM(fs.revenue_usd) DESC) AS revenue_rank
FROM fact_sessions fs
JOIN dim_traffic_source ts ON fs.source_key = ts.source_key
WHERE fs.is_bot = 0
GROUP BY ts.channel, ts.utm_source, ts.utm_medium, ts.utm_campaign
ORDER BY sessions DESC;

-- Q4: Top 15 Pages Performance (Pageviews, Unique Visitors, Entrances, Exit Rate, Scroll, Load)
SELECT *
FROM (
    SELECT
        p.page_path,
        p.page_category,
        p.funnel_stage_name,
        COUNT(*) AS pageviews,
        COUNT(DISTINCT e.user_key) AS unique_visitors,
        SUM(e.is_entrance) AS entrances,
        SUM(e.is_exit) AS exits,
        ROUND(100.0 * SUM(e.is_exit) / NULLIF(COUNT(*), 0), 2) AS exit_rate_pct,
        ROUND(AVG(e.scroll_depth_pct), 1) AS avg_scroll_pct,
        ROUND(AVG(e.page_load_ms), 0) AS avg_load_ms,
        RANK() OVER (ORDER BY COUNT(*) DESC) AS pv_rank
    FROM fact_web_events e
    JOIN dim_page p ON e.page_key = p.page_key
    WHERE e.is_bot = 0
    GROUP BY p.page_path, p.page_category, p.funnel_stage_name
)
WHERE pv_rank <= 15
ORDER BY pv_rank;

-- Q5: Landing Page Bounce Rate vs. Engaged Single-Page Rate (Blog Insight Query)
SELECT
    p.page_path AS landing_page,
    p.page_category,
    COUNT(*) AS entries,
    SUM(fs.is_bounce) AS classic_bounces,
    ROUND(100.0 * SUM(fs.is_bounce) / NULLIF(COUNT(*), 0), 2) AS classic_bounce_rate_pct,
    SUM(CASE WHEN fs.event_count = 1 AND fs.is_engaged_session = 1 THEN 1 ELSE 0 END) AS engaged_single_page,
    SUM(fs.is_converted) AS conversions,
    ROUND(100.0 * SUM(fs.is_converted) / NULLIF(COUNT(*), 0), 2) AS conv_rate_pct
FROM fact_sessions fs
JOIN dim_page p ON fs.landing_page_key = p.page_key
WHERE fs.is_bot = 0
GROUP BY p.page_path, p.page_category
ORDER BY entries DESC;

-- Q6: Device & Browser Performance Gap (Desktop vs Mobile vs Tablet)
SELECT
    dv.device_category,
    dv.browser_name,
    COUNT(*) AS sessions,
    ROUND(100.0 * SUM(fs.is_bounce) / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    ROUND(AVG(fs.avg_page_load_ms), 0) AS avg_load_ms,
    ROUND(AVG(fs.event_count), 2) AS pages_per_session,
    ROUND(100.0 * SUM(fs.is_converted) / NULLIF(COUNT(*), 0), 2) AS conv_rate_pct,
    SUM(fs.revenue_usd) AS revenue_usd
FROM fact_sessions fs
JOIN dim_device dv ON fs.device_key = dv.device_key
WHERE fs.is_bot = 0
GROUP BY ROLLUP (dv.device_category, dv.browser_name)
ORDER BY dv.device_category NULLS LAST, sessions DESC;

-- Q7: Hour-of-Day x Day-of-Week Heatmap (Comparing Visitor Local Time vs UTC)
SELECT
    d.day_of_week_num,
    d.day_of_week_name,
    fs.session_hour_local AS hour_local,
    COUNT(*) AS local_sessions,
    ROUND(100.0 * SUM(fs.is_converted) / NULLIF(COUNT(*), 0), 2) AS local_conv_rate_pct
FROM fact_sessions fs
JOIN dim_date d ON fs.date_key_utc = d.date_key
WHERE fs.is_bot = 0
GROUP BY d.day_of_week_num, d.day_of_week_name, fs.session_hour_local
ORDER BY d.day_of_week_num, fs.session_hour_local;

-- Q8: New vs. Returning Visitor Behaviour
SELECT
    CASE WHEN is_returning_visitor = 1 THEN 'Returning Visitor' ELSE 'New Visitor' END AS visitor_type,
    COUNT(*) AS sessions,
    COUNT(DISTINCT user_key) AS unique_users,
    ROUND(100.0 * SUM(is_bounce) / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    ROUND(AVG(event_count), 2) AS avg_pages_per_session,
    ROUND(AVG(session_duration_sec), 1) AS avg_duration_sec,
    ROUND(100.0 * SUM(is_converted) / NULLIF(COUNT(*), 0), 2) AS conv_rate_pct,
    SUM(revenue_usd) AS revenue_usd
FROM fact_sessions
WHERE is_bot = 0
GROUP BY is_returning_visitor;

-- Q9: Bot Traffic & Timezone Boundary Shift Audit
SELECT
    bot_reason,
    COUNT(*) AS sessions,
    SUM(event_count) AS total_events,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS session_share_pct,
    SUM(tz_date_shifted) AS tz_shifted_sessions
FROM fact_sessions
GROUP BY bot_reason
ORDER BY sessions DESC;

-- Q10: Manual Spot-Check Query for Deterministic Fixture Users
SELECT
    fs.visitor_key,
    fs.session_id,
    fs.session_start_utc,
    fs.session_start_local,
    fs.visitor_timezone,
    fs.tz_date_shifted,
    fs.event_count,
    fs.session_duration_sec,
    fs.is_bounce,
    fs.is_engaged_session,
    fs.is_converted,
    fs.revenue_usd,
    fs.is_bot,
    fs.bot_reason
FROM fact_sessions fs
WHERE fs.visitor_key LIKE '%FIX%'
ORDER BY fs.visitor_key, fs.session_start_utc;
