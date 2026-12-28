-- =============================================================================
-- Project 28: Website Traffic and User Behaviour Analysis
-- Script    : 05_reporting_views.sql
-- Target    : Oracle Database 19c / 21c / 23c
-- Purpose   : Power BI-ready reporting views (vw_*) for DirectQuery or Import
-- =============================================================================

CREATE OR REPLACE VIEW vw_kpi_summary AS
SELECT
    COUNT(CASE WHEN is_bot = 0 THEN 1 END) AS human_sessions,
    COUNT(CASE WHEN is_bot = 1 THEN 1 END) AS bot_sessions,
    COUNT(DISTINCT CASE WHEN is_bot = 0 THEN user_key END) AS unique_human_visitors,
    SUM(CASE WHEN is_bot = 0 THEN event_count ELSE 0 END) AS human_pageviews,
    ROUND(100.0 * SUM(CASE WHEN is_bot = 0 THEN is_bounce ELSE 0 END)
          / NULLIF(COUNT(CASE WHEN is_bot = 0 THEN 1 END), 0), 2) AS bounce_rate_pct,
    ROUND(AVG(CASE WHEN is_bot = 0 THEN session_duration_sec END), 1) AS avg_session_duration_sec,
    ROUND(AVG(CASE WHEN is_bot = 0 THEN event_count END), 2) AS pages_per_session,
    SUM(CASE WHEN is_bot = 0 THEN is_converted ELSE 0 END) AS conversions,
    ROUND(100.0 * SUM(CASE WHEN is_bot = 0 THEN is_converted ELSE 0 END)
          / NULLIF(COUNT(CASE WHEN is_bot = 0 THEN 1 END), 0), 2) AS conversion_rate_pct,
    SUM(CASE WHEN is_bot = 0 THEN revenue_usd ELSE 0 END) AS total_revenue_usd,
    ROUND(100.0 * COUNT(CASE WHEN is_bot = 1 THEN 1 END) / NULLIF(COUNT(*), 0), 2) AS bot_session_pct
FROM fact_sessions;

CREATE OR REPLACE VIEW vw_daily_traffic_trend AS
SELECT
    d.full_date,
    d.year_month,
    d.quarter_label,
    d.day_of_week_name,
    d.is_weekend,
    fs.is_bot,
    COUNT(*) AS sessions,
    COUNT(DISTINCT fs.user_key) AS unique_visitors,
    SUM(fs.event_count) AS pageviews,
    SUM(fs.is_bounce) AS bounce_sessions,
    SUM(fs.is_engaged_session) AS engaged_sessions,
    SUM(fs.is_converted) AS converted_sessions,
    SUM(fs.revenue_usd) AS revenue_usd
FROM fact_sessions fs
JOIN dim_date d ON fs.date_key_utc = d.date_key
GROUP BY d.full_date, d.year_month, d.quarter_label, d.day_of_week_name, d.is_weekend, fs.is_bot;

CREATE OR REPLACE VIEW vw_conversion_funnel AS
SELECT
    1 AS stage_order,
    'Landing' AS stage_name,
    COUNT(*) AS sessions
FROM fact_sessions WHERE is_bot = 0
UNION ALL
SELECT 2, 'Product View', SUM(reached_product) FROM fact_sessions WHERE is_bot = 0
UNION ALL
SELECT 3, 'Pricing / Cart', SUM(reached_pricing_cart) FROM fact_sessions WHERE is_bot = 0
UNION ALL
SELECT 4, 'Checkout Start', SUM(reached_checkout) FROM fact_sessions WHERE is_bot = 0
UNION ALL
SELECT 5, 'Conversion', SUM(is_converted) FROM fact_sessions WHERE is_bot = 0;

CREATE OR REPLACE VIEW vw_top_pages AS
SELECT
    p.page_key,
    p.page_path,
    p.page_title,
    p.page_category,
    p.funnel_stage_name,
    COUNT(*) AS pageviews,
    COUNT(DISTINCT e.user_key) AS unique_visitors,
    SUM(e.is_entrance) AS entrances,
    SUM(e.is_exit) AS exits,
    ROUND(100.0 * SUM(e.is_exit) / NULLIF(COUNT(*), 0), 2) AS exit_rate_pct,
    ROUND(AVG(e.scroll_depth_pct), 1) AS avg_scroll_depth_pct,
    ROUND(AVG(e.page_load_ms), 0) AS avg_load_ms
FROM fact_web_events e
JOIN dim_page p ON e.page_key = p.page_key
WHERE e.is_bot = 0
GROUP BY p.page_key, p.page_path, p.page_title, p.page_category, p.funnel_stage_name;

CREATE OR REPLACE VIEW vw_traffic_sources AS
SELECT
    ts.source_key,
    ts.channel,
    ts.utm_source,
    ts.utm_medium,
    ts.utm_campaign,
    COUNT(*) AS sessions,
    COUNT(DISTINCT fs.user_key) AS unique_visitors,
    SUM(fs.is_bounce) AS bounces,
    ROUND(100.0 * SUM(fs.is_bounce) / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    SUM(fs.is_converted) AS conversions,
    ROUND(100.0 * SUM(fs.is_converted) / NULLIF(COUNT(*), 0), 2) AS conversion_rate_pct,
    SUM(fs.revenue_usd) AS revenue_usd
FROM fact_sessions fs
JOIN dim_traffic_source ts ON fs.source_key = ts.source_key
WHERE fs.is_bot = 0
GROUP BY ts.source_key, ts.channel, ts.utm_source, ts.utm_medium, ts.utm_campaign;

CREATE OR REPLACE VIEW vw_device_browser_stats AS
SELECT
    dv.device_category,
    dv.os_name,
    dv.browser_name,
    COUNT(*) AS sessions,
    ROUND(100.0 * SUM(fs.is_bounce) / NULLIF(COUNT(*), 0), 2) AS bounce_rate_pct,
    ROUND(AVG(fs.avg_page_load_ms), 0) AS avg_load_ms,
    ROUND(AVG(fs.session_duration_sec), 1) AS avg_duration_sec,
    SUM(fs.is_converted) AS conversions,
    ROUND(100.0 * SUM(fs.is_converted) / NULLIF(COUNT(*), 0), 2) AS conversion_rate_pct,
    SUM(fs.revenue_usd) AS revenue_usd
FROM fact_sessions fs
JOIN dim_device dv ON fs.device_key = dv.device_key
WHERE fs.is_bot = 0
GROUP BY dv.device_category, dv.os_name, dv.browser_name;

CREATE OR REPLACE VIEW vw_hourly_heatmap AS
SELECT
    d.day_of_week_num,
    d.day_of_week_name,
    fs.session_hour_utc,
    fs.session_hour_local,
    fs.visitor_timezone,
    COUNT(*) AS sessions,
    SUM(fs.is_bounce) AS bounces,
    SUM(fs.is_converted) AS conversions
FROM fact_sessions fs
JOIN dim_date d ON fs.date_key_utc = d.date_key
WHERE fs.is_bot = 0
GROUP BY d.day_of_week_num, d.day_of_week_name, fs.session_hour_utc, fs.session_hour_local, fs.visitor_timezone;

CREATE OR REPLACE VIEW vw_bot_audit AS
SELECT
    d.full_date,
    fs.bot_reason,
    fs.country_code,
    COUNT(*) AS sessions,
    SUM(fs.event_count) AS events_count,
    SUM(fs.tz_date_shifted) AS tz_shifted_sessions
FROM fact_sessions fs
JOIN dim_date d ON fs.date_key_utc = d.date_key
GROUP BY d.full_date, fs.bot_reason, fs.country_code;
