LOAD DATA
INFILE '../data/raw/raw_web_events.csv'
BADFILE 'stg_web_events.bad'
DISCARDFILE 'stg_web_events.dsc'
TRUNCATE
INTO TABLE stg_web_events
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    event_id,
    event_timestamp_local,
    visitor_timezone,
    user_id,
    client_id,
    event_type,
    page_url,
    referrer_url,
    utm_source,
    utm_medium,
    utm_campaign,
    device_category,
    os_name,
    browser_name,
    user_agent,
    country_code,
    ip_address,
    page_load_ms,
    scroll_depth_pct,
    revenue_usd,
    order_id
)
