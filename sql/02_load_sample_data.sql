-- =============================================================================
-- Project 28: Website Traffic and User Behaviour Analysis
-- Script    : 02_load_sample_data.sql
-- Target    : Oracle Database 19c / 21c / 23c
-- Purpose   : Populate core dimensions + verification fixture batch directly
--             (For full CSV bulk loading, use SQL*Loader control files in
--              sql/02_load_data_ctl/.)
-- =============================================================================

-- Populate dim_time (24 hourly buckets)
INSERT INTO dim_time (hour_key, hour_24, hour_12_label, day_period)
SELECT
    LEVEL - 1 AS hour_key,
    LPAD(LEVEL - 1, 2, '0') || ':00' AS hour_24,
    LTRIM(TO_CHAR(TO_DATE(LPAD(LEVEL - 1, 2, '0'), 'HH24'), 'HH AM'), '0') AS hour_12_label,
    CASE
        WHEN LEVEL - 1 BETWEEN 5 AND 11  THEN 'Morning'
        WHEN LEVEL - 1 BETWEEN 12 AND 16 THEN 'Afternoon'
        WHEN LEVEL - 1 BETWEEN 17 AND 20 THEN 'Evening'
        ELSE 'Night'
    END AS day_period
FROM dual
CONNECT BY LEVEL <= 24;

-- Populate dim_date (2026-06-30 through 2026-09-30 inclusive of TZ shifts)
INSERT INTO dim_date (
    date_key, full_date, year_num, quarter_label, month_num, month_name,
    year_month, week_of_year, day_of_month, day_of_week_num, day_of_week_name, is_weekend
)
SELECT
    TO_NUMBER(TO_CHAR(d, 'YYYYMMDD')) AS date_key,
    d AS full_date,
    EXTRACT(YEAR FROM d) AS year_num,
    'Q' || TO_CHAR(d, 'Q') AS quarter_label,
    EXTRACT(MONTH FROM d) AS month_num,
    RTRIM(TO_CHAR(d, 'Month')) AS month_name,
    TO_CHAR(d, 'YYYY-MM') AS year_month,
    TO_NUMBER(TO_CHAR(d, 'IW')) AS week_of_year,
    EXTRACT(DAY FROM d) AS day_of_month,
    TO_NUMBER(TO_CHAR(d, 'D')) AS day_of_week_num,
    RTRIM(TO_CHAR(d, 'Day')) AS day_of_week_name,
    CASE WHEN TO_CHAR(d, 'DY', 'NLS_DATE_LANGUAGE=ENGLISH') IN ('SAT', 'SUN') THEN 1 ELSE 0 END AS is_weekend
FROM (
    SELECT DATE '2026-06-30' + LEVEL - 1 AS d
    FROM dual
    CONNECT BY LEVEL <= 93
);

-- Populate sample staging rows covering timezone crossing, 31-min split, bounce, bot, and full funnel
INSERT INTO stg_web_events (
    event_id, event_timestamp_local, visitor_timezone, user_id, client_id,
    event_type, page_url, referrer_url, utm_source, utm_medium, utm_campaign,
    device_category, os_name, browser_name, user_agent, country_code,
    ip_address, page_load_ms, scroll_depth_pct, revenue_usd, order_id
) VALUES (
    'EVT-SMOKE-01', '2026-08-15T01:15:00+05:30', 'Asia/Kolkata', 'USR-FIX-01', 'CLI-FIX-01',
    'page_view', 'https://www.novacart.example/', 'https://www.google.com/', 'google', 'organic', '(not set)',
    'Desktop', 'Windows', 'Chrome', 'Mozilla/5.0 Chrome/128.0', 'IN', '103.21.45.10', 840, 62, 0, NULL
);

INSERT INTO stg_web_events (
    event_id, event_timestamp_local, visitor_timezone, user_id, client_id,
    event_type, page_url, referrer_url, utm_source, utm_medium, utm_campaign,
    device_category, os_name, browser_name, user_agent, country_code,
    ip_address, page_load_ms, scroll_depth_pct, revenue_usd, order_id
) VALUES (
    'EVT-SMOKE-02', '2026-08-16T10:00:00+00:00', 'UTC', 'USR-FIX-03', 'CLI-FIX-03',
    'page_view', 'https://www.novacart.example/', NULL, 'direct', '(none)', '(direct)',
    'Desktop', 'Windows', 'Chrome', 'Mozilla/5.0 Chrome/128.0', 'GB', '82.14.99.21', 680, 45, 0, NULL
);

INSERT INTO stg_web_events (
    event_id, event_timestamp_local, visitor_timezone, user_id, client_id,
    event_type, page_url, referrer_url, utm_source, utm_medium, utm_campaign,
    device_category, os_name, browser_name, user_agent, country_code,
    ip_address, page_load_ms, scroll_depth_pct, revenue_usd, order_id
) VALUES (
    'EVT-SMOKE-03', '2026-08-16T10:41:00+00:00', 'UTC', 'USR-FIX-03', 'CLI-FIX-03',
    'page_view', 'https://www.novacart.example/pricing', NULL, 'direct', '(none)', '(direct)',
    'Desktop', 'Windows', 'Chrome', 'Mozilla/5.0 Chrome/128.0', 'GB', '82.14.99.21', 690, 65, 0, NULL
);

INSERT INTO stg_web_events (
    event_id, event_timestamp_local, visitor_timezone, user_id, client_id,
    event_type, page_url, referrer_url, utm_source, utm_medium, utm_campaign,
    device_category, os_name, browser_name, user_agent, country_code,
    ip_address, page_load_ms, scroll_depth_pct, revenue_usd, order_id
) VALUES (
    'EVT-SMOKE-04', '2026-08-20T03:00:00+00:00', 'UTC', 'USR-FIX-08', 'CLI-FIX-08',
    'page_view', 'https://www.novacart.example/robots.txt', NULL, 'direct', '(none)', '(direct)',
    'Bot', 'Unknown', 'Googlebot', 'Mozilla/5.0 (compatible; Googlebot/2.1)', 'US', '66.249.66.12', 180, 0, 0, NULL
);

COMMIT;
