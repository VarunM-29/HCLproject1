-- =============================================================================
-- Project 28: Website Traffic and User Behaviour Analysis
-- Script    : 03_etl_transform.sql
-- Target    : Oracle Database 19c / 21c / 23c
-- Purpose   : Pure Oracle SQL equivalent of the Python cleaning, timezone
--             normalisation, 3-rule bot filtering, and 30-min sessionisation
--             logic using LAG() and SUM() OVER () window functions.
-- =============================================================================

-- Note: This script illustrates the complete Oracle SQL ETL transformation
--       from stg_web_events. It can be executed as a standalone CTE query
--       or wrapped inside a CTAS / MERGE load step.

WITH deduped AS (
    -- 1. Deduplicate event_id & drop invalid/future timestamps
    SELECT
        s.*,
        ROW_NUMBER() OVER (PARTITION BY s.event_id ORDER BY s.loaded_at) AS rn
    FROM stg_web_events s
    WHERE s.event_timestamp_local IS NOT NULL
      AND REGEXP_LIKE(s.event_timestamp_local, '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}')
),
normalised AS (
    -- 2. Timezone normalisation to UTC, URL canonicalisation, visitor fallback
    SELECT
        d.event_id,
        NVL(NULLIF(TRIM(d.user_id), ''), 'ANON::' || NVL(d.client_id, d.event_id)) AS visitor_key,
        TRIM(d.client_id) AS client_id,
        CAST(
            TO_TIMESTAMP_TZ(REPLACE(d.event_timestamp_local, 'Z', '+00:00'), 'YYYY-MM-DD"T"HH24:MI:SSTZH:TZM')
            AT TIME ZONE 'UTC' AS TIMESTAMP
        ) AS event_ts_utc,
        d.event_timestamp_local,
        NVL(d.visitor_timezone, 'UTC') AS visitor_timezone,
        LOWER(
            RTRIM(
                REGEXP_REPLACE(
                    REGEXP_REPLACE(NVL(d.page_url, '/'), '^https?://[^/]+', ''),
                    '\?.*$', ''
                ),
                '/'
            )
        ) AS raw_path,
        LOWER(NVL(TRIM(d.utm_source), 'direct'))   AS utm_source,
        LOWER(NVL(TRIM(d.utm_medium), '(none)'))   AS utm_medium,
        LOWER(NVL(TRIM(d.utm_campaign), '(not set)')) AS utm_campaign,
        NVL(d.event_type, 'page_view') AS event_type,
        d.device_category,
        d.os_name,
        d.browser_name,
        d.user_agent,
        UPPER(NVL(d.country_code, 'ZZ')) AS country_code,
        CASE
            WHEN d.page_load_ms IS NULL OR d.page_load_ms <= 0 THEN NULL
            WHEN d.page_load_ms > 15000 THEN 15000
            ELSE d.page_load_ms
        END AS page_load_ms,
        LEAST(100, GREATEST(0, NVL(d.scroll_depth_pct, 0))) AS scroll_depth_pct,
        GREATEST(0, NVL(d.revenue_usd, 0)) AS revenue_usd
    FROM deduped d
    WHERE d.rn = 1
),
burst_clients AS (
    -- 3a. Bot Rule 2: >= 10 requests in a rolling 10-second window per client_id
    SELECT DISTINCT client_id
    FROM (
        SELECT
            client_id,
            COUNT(*) OVER (
                PARTITION BY client_id
                ORDER BY event_ts_utc
                RANGE BETWEEN INTERVAL '10' SECOND PRECEDING AND CURRENT ROW
            ) AS hits_in_10s
        FROM normalised
    )
    WHERE hits_in_10s >= 10
),
suspicious_clients AS (
    -- 3b. Bot Rule 3: Clients probing security/honeypot endpoints
    SELECT DISTINCT client_id
    FROM normalised
    WHERE NVL(NULLIF(raw_path, ''), '/') IN (
        '/.env', '/wp-login.php', '/wp-admin', '/phpmyadmin', '/xmlrpc.php', '/.git/config'
    )
),
bot_flagged AS (
    -- 3c. Combine all 3 bot detection rules (matches Python config.py)
    SELECT
        n.*,
        NVL(NULLIF(n.raw_path, ''), '/') AS page_path,
        CASE
            WHEN REGEXP_LIKE(
                NVL(n.user_agent, ''),
                '(bot|crawler|spider|slurp|scraper|headlesschrome|phantomjs|selenium|python-requests|python-urllib|curl/|wget/|scrapy|ahrefsbot|semrushbot)',
                'i'
            ) THEN 'known_bot_ua'
            WHEN sc.client_id IS NOT NULL THEN 'suspicious_path'
            WHEN bc.client_id IS NOT NULL THEN 'high_frequency_burst'
            ELSE 'human'
        END AS bot_reason,
        CASE
            WHEN REGEXP_LIKE(
                NVL(n.user_agent, ''),
                '(bot|crawler|spider|slurp|scraper|headlesschrome|phantomjs|selenium|python-requests|python-urllib|curl/|wget/|scrapy|ahrefsbot|semrushbot)',
                'i'
            )
            OR sc.client_id IS NOT NULL
            OR bc.client_id IS NOT NULL
            THEN 1 ELSE 0
        END AS is_bot
    FROM normalised n
    LEFT JOIN suspicious_clients sc ON n.client_id = sc.client_id
    LEFT JOIN burst_clients      bc ON n.client_id = bc.client_id
),
with_gaps AS (
    -- 4. Compute inactivity gap in seconds between consecutive events per visitor
    SELECT
        b.*,
        LAG(b.event_ts_utc) OVER (
            PARTITION BY b.visitor_key
            ORDER BY b.event_ts_utc, b.event_id
        ) AS prev_event_ts_utc
    FROM bot_flagged b
),
session_boundaries AS (
    -- 5. Start a new session when inactivity gap > 1800 seconds (30 minutes)
    SELECT
        g.*,
        CASE
            WHEN g.prev_event_ts_utc IS NULL THEN 1
            WHEN (CAST(g.event_ts_utc AS DATE) - CAST(g.prev_event_ts_utc AS DATE)) * 86400 > 1800 THEN 1
            ELSE 0
        END AS is_new_session
    FROM with_gaps g
),
sessionised AS (
    -- 6. Assign deterministic session number via running SUM()
    SELECT
        sb.*,
        SUM(sb.is_new_session) OVER (
            PARTITION BY sb.visitor_key
            ORDER BY sb.event_ts_utc, sb.event_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS session_num_for_user
    FROM session_boundaries sb
)
-- 7. Aggregate event rows into session-level summary (matching fact_sessions)
SELECT
    visitor_key || '#' || session_num_for_user AS session_id_oracle,
    visitor_key,
    session_num_for_user,
    MIN(event_ts_utc) AS session_start_utc,
    MAX(event_ts_utc) AS session_end_utc,
    ROUND((CAST(MAX(event_ts_utc) AS DATE) - CAST(MIN(event_ts_utc) AS DATE)) * 86400) AS session_duration_sec,
    COUNT(*) AS event_count,
    CASE WHEN COUNT(*) = 1 THEN 1 ELSE 0 END AS is_bounce,
    MAX(CASE WHEN page_path IN ('/products','/products/wms-pro','/products/demand-planner',
                                '/products/barcode-kit','/products/track-sensor','/features','/case-studies')
             THEN 1 ELSE 0 END) AS reached_product,
    MAX(CASE WHEN page_path IN ('/pricing','/cart','/request-quote') THEN 1 ELSE 0 END) AS reached_pricing_cart,
    MAX(CASE WHEN page_path IN ('/checkout','/demo-booking') THEN 1 ELSE 0 END) AS reached_checkout,
    MAX(CASE WHEN page_path IN ('/order-confirmation','/thank-you')
               OR event_type IN ('purchase','generate_lead') THEN 1 ELSE 0 END) AS is_converted,
    SUM(revenue_usd) AS revenue_usd,
    MAX(is_bot) AS is_bot,
    MAX(CASE WHEN is_bot = 1 THEN bot_reason END) AS bot_reason
FROM sessionised
GROUP BY visitor_key, session_num_for_user
ORDER BY session_start_utc, visitor_key;
