-- =============================================================================
-- Project 28: Website Traffic and User Behaviour Analysis
-- Script    : 01_ddl_schema.sql
-- Target    : Oracle Database 19c / 21c / 23c
-- Purpose   : Star-schema DDL (staging + dimensions + fact tables + indexes)
-- =============================================================================

-- Clean teardown (safe to run repeatedly in a dev schema)
BEGIN EXECUTE IMMEDIATE 'DROP TABLE fact_web_events CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE fact_sessions CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE stg_web_events CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_user CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_device CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_traffic_source CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_page CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_time CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_date CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE etl_audit_log CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/

-- -----------------------------------------------------------------------------
-- 1. STAGING TABLE (Raw Clickstream Ingestion)
-- -----------------------------------------------------------------------------
CREATE TABLE stg_web_events (
    event_id               VARCHAR2(40)   NOT NULL,
    event_timestamp_local  VARCHAR2(50),
    visitor_timezone       VARCHAR2(60),
    user_id                VARCHAR2(40),
    client_id              VARCHAR2(40),
    event_type             VARCHAR2(30),
    page_url               VARCHAR2(500),
    referrer_url           VARCHAR2(500),
    utm_source             VARCHAR2(80),
    utm_medium             VARCHAR2(80),
    utm_campaign           VARCHAR2(120),
    device_category        VARCHAR2(30),
    os_name                VARCHAR2(40),
    browser_name           VARCHAR2(60),
    user_agent             VARCHAR2(400),
    country_code           VARCHAR2(5),
    ip_address             VARCHAR2(45),
    page_load_ms           NUMBER(10),
    scroll_depth_pct       NUMBER(5),
    revenue_usd            NUMBER(12,2),
    order_id               VARCHAR2(40),
    loaded_at              TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP
);

COMMENT ON TABLE stg_web_events IS 'Raw clickstream landing table prior to cleaning, bot detection, and UTC normalisation.';

-- -----------------------------------------------------------------------------
-- 2. DIMENSION TABLES
-- -----------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key          NUMBER(8)     NOT NULL,
    full_date         DATE          NOT NULL,
    year_num          NUMBER(4)     NOT NULL,
    quarter_label     VARCHAR2(4)   NOT NULL,
    month_num         NUMBER(2)     NOT NULL,
    month_name        VARCHAR2(15)  NOT NULL,
    year_month        VARCHAR2(7)   NOT NULL,
    week_of_year      NUMBER(2)     NOT NULL,
    day_of_month      NUMBER(2)     NOT NULL,
    day_of_week_num   NUMBER(1)     NOT NULL,
    day_of_week_name  VARCHAR2(12)  NOT NULL,
    is_weekend        NUMBER(1)     NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key),
    CONSTRAINT ck_dim_date_weekend CHECK (is_weekend IN (0, 1)),
    CONSTRAINT ck_dim_date_dow CHECK (day_of_week_num BETWEEN 1 AND 7)
);

CREATE TABLE dim_time (
    hour_key       NUMBER(2)     NOT NULL,
    hour_24        VARCHAR2(5)   NOT NULL,
    hour_12_label  VARCHAR2(10)  NOT NULL,
    day_period     VARCHAR2(15)  NOT NULL,
    CONSTRAINT pk_dim_time PRIMARY KEY (hour_key),
    CONSTRAINT ck_dim_time_hour CHECK (hour_key BETWEEN 0 AND 23)
);

CREATE TABLE dim_page (
    page_key           NUMBER(10)     NOT NULL,
    page_path          VARCHAR2(250)  NOT NULL,
    page_title         VARCHAR2(150)  NOT NULL,
    page_category      VARCHAR2(50)   NOT NULL,
    funnel_stage_num   NUMBER(1)      NOT NULL,
    funnel_stage_name  VARCHAR2(40)   NOT NULL,
    CONSTRAINT pk_dim_page PRIMARY KEY (page_key),
    CONSTRAINT uq_dim_page_path UNIQUE (page_path),
    CONSTRAINT ck_dim_page_stage CHECK (funnel_stage_num BETWEEN 0 AND 5)
);

CREATE TABLE dim_traffic_source (
    source_key    NUMBER(10)     NOT NULL,
    channel       VARCHAR2(40)   NOT NULL,
    utm_source    VARCHAR2(80)   NOT NULL,
    utm_medium    VARCHAR2(80)   NOT NULL,
    utm_campaign  VARCHAR2(120)  NOT NULL,
    CONSTRAINT pk_dim_traffic_source PRIMARY KEY (source_key),
    CONSTRAINT uq_dim_traffic_source UNIQUE (channel, utm_source, utm_medium, utm_campaign)
);

CREATE TABLE dim_device (
    device_key       NUMBER(10)    NOT NULL,
    device_category  VARCHAR2(30)  NOT NULL,
    os_name          VARCHAR2(40)  NOT NULL,
    browser_name     VARCHAR2(60)  NOT NULL,
    CONSTRAINT pk_dim_device PRIMARY KEY (device_key),
    CONSTRAINT uq_dim_device UNIQUE (device_category, os_name, browser_name)
);

CREATE TABLE dim_user (
    user_key              NUMBER(10)     NOT NULL,
    visitor_key           VARCHAR2(60)   NOT NULL,
    user_id               VARCHAR2(40),
    client_id             VARCHAR2(40)   NOT NULL,
    is_identified_user    NUMBER(1)      NOT NULL,
    is_bot                NUMBER(1)      NOT NULL,
    first_seen_date_utc   DATE           NOT NULL,
    last_seen_date_utc    DATE           NOT NULL,
    primary_country_code  VARCHAR2(5)    NOT NULL,
    primary_timezone      VARCHAR2(60)   NOT NULL,
    total_sessions        NUMBER(10)     DEFAULT 0 NOT NULL,
    total_events          NUMBER(10)     DEFAULT 0 NOT NULL,
    lifetime_revenue_usd  NUMBER(14,2)   DEFAULT 0 NOT NULL,
    CONSTRAINT pk_dim_user PRIMARY KEY (user_key),
    CONSTRAINT uq_dim_user_visitor UNIQUE (visitor_key),
    CONSTRAINT ck_dim_user_flags CHECK (is_identified_user IN (0, 1) AND is_bot IN (0, 1))
);

-- -----------------------------------------------------------------------------
-- 3. FACT TABLES
-- -----------------------------------------------------------------------------
CREATE TABLE fact_sessions (
    session_id               VARCHAR2(30)   NOT NULL,
    user_key                 NUMBER(10)     NOT NULL,
    visitor_key              VARCHAR2(60)   NOT NULL,
    session_number_for_user  NUMBER(8)      NOT NULL,
    is_returning_visitor     NUMBER(1)      NOT NULL,
    session_start_utc        TIMESTAMP      NOT NULL,
    session_end_utc          TIMESTAMP      NOT NULL,
    session_start_local      VARCHAR2(50)   NOT NULL,
    date_key_utc             NUMBER(8)      NOT NULL,
    session_hour_utc         NUMBER(2)      NOT NULL,
    session_hour_local       NUMBER(2)      NOT NULL,
    visitor_timezone         VARCHAR2(60)   NOT NULL,
    utc_offset               VARCHAR2(10)   NOT NULL,
    tz_date_shifted          NUMBER(1)      NOT NULL,
    country_code             VARCHAR2(5)    NOT NULL,
    country_name             VARCHAR2(60)   NOT NULL,
    source_key               NUMBER(10)     NOT NULL,
    device_key               NUMBER(10)     NOT NULL,
    landing_page_key         NUMBER(10)     NOT NULL,
    exit_page_key            NUMBER(10)     NOT NULL,
    referrer_domain          VARCHAR2(120),
    event_count              NUMBER(8)      NOT NULL,
    page_view_count          NUMBER(8)      NOT NULL,
    session_duration_sec     NUMBER(10)     NOT NULL,
    avg_page_load_ms         NUMBER(10,1),
    max_scroll_depth_pct     NUMBER(3)      NOT NULL,
    is_bounce                NUMBER(1)      NOT NULL,
    is_engaged_session       NUMBER(1)      NOT NULL,
    reached_landing          NUMBER(1)      NOT NULL,
    reached_product          NUMBER(1)      NOT NULL,
    reached_pricing_cart     NUMBER(1)      NOT NULL,
    reached_checkout         NUMBER(1)      NOT NULL,
    is_converted             NUMBER(1)      NOT NULL,
    max_funnel_stage         NUMBER(1)      NOT NULL,
    revenue_usd              NUMBER(12,2)   DEFAULT 0 NOT NULL,
    is_bot                   NUMBER(1)      NOT NULL,
    bot_reason               VARCHAR2(40)   NOT NULL,
    CONSTRAINT pk_fact_sessions PRIMARY KEY (session_id),
    CONSTRAINT fk_fs_user   FOREIGN KEY (user_key)         REFERENCES dim_user (user_key),
    CONSTRAINT fk_fs_date   FOREIGN KEY (date_key_utc)     REFERENCES dim_date (date_key),
    CONSTRAINT fk_fs_hour   FOREIGN KEY (session_hour_utc) REFERENCES dim_time (hour_key),
    CONSTRAINT fk_fs_source FOREIGN KEY (source_key)       REFERENCES dim_traffic_source (source_key),
    CONSTRAINT fk_fs_device FOREIGN KEY (device_key)       REFERENCES dim_device (device_key),
    CONSTRAINT fk_fs_land   FOREIGN KEY (landing_page_key) REFERENCES dim_page (page_key),
    CONSTRAINT fk_fs_exit   FOREIGN KEY (exit_page_key)    REFERENCES dim_page (page_key),
    CONSTRAINT ck_fs_flags  CHECK (
        is_returning_visitor IN (0,1) AND is_bounce IN (0,1) AND
        is_engaged_session   IN (0,1) AND is_converted IN (0,1) AND
        is_bot               IN (0,1) AND tz_date_shifted IN (0,1)
    ),
    CONSTRAINT ck_fs_scroll CHECK (max_scroll_depth_pct BETWEEN 0 AND 100),
    CONSTRAINT ck_fs_dur    CHECK (session_duration_sec >= 0),
    CONSTRAINT ck_fs_rev    CHECK (revenue_usd >= 0)
);

CREATE TABLE fact_web_events (
    event_id                   VARCHAR2(40)   NOT NULL,
    session_id                 VARCHAR2(30)   NOT NULL,
    user_key                   NUMBER(10)     NOT NULL,
    date_key_utc               NUMBER(8)      NOT NULL,
    date_key_local             NUMBER(8)      NOT NULL,
    event_hour_utc             NUMBER(2)      NOT NULL,
    event_hour_local           NUMBER(2)      NOT NULL,
    page_key                   NUMBER(10)     NOT NULL,
    source_key                 NUMBER(10)     NOT NULL,
    device_key                 NUMBER(10)     NOT NULL,
    event_seq_in_session       NUMBER(8)      NOT NULL,
    is_new_session             NUMBER(1)      NOT NULL,
    time_since_prev_event_sec  NUMBER(10)     DEFAULT 0 NOT NULL,
    event_timestamp_utc        TIMESTAMP      NOT NULL,
    event_timestamp_local      VARCHAR2(50)   NOT NULL,
    visitor_timezone           VARCHAR2(60)   NOT NULL,
    tz_date_shifted            NUMBER(1)      NOT NULL,
    event_type                 VARCHAR2(30)   NOT NULL,
    canonical_url              VARCHAR2(500)  NOT NULL,
    referrer_domain            VARCHAR2(120),
    country_code               VARCHAR2(5)    NOT NULL,
    ip_address                 VARCHAR2(45),
    is_entrance                NUMBER(1)      NOT NULL,
    is_exit                    NUMBER(1)      NOT NULL,
    page_load_ms               NUMBER(10),
    scroll_depth_pct           NUMBER(3)      NOT NULL,
    revenue_usd                NUMBER(12,2)   DEFAULT 0 NOT NULL,
    order_id                   VARCHAR2(40),
    is_bot                     NUMBER(1)      NOT NULL,
    bot_reason                 VARCHAR2(40)   NOT NULL,
    CONSTRAINT pk_fact_web_events PRIMARY KEY (event_id),
    CONSTRAINT fk_fe_session FOREIGN KEY (session_id)     REFERENCES fact_sessions (session_id),
    CONSTRAINT fk_fe_user    FOREIGN KEY (user_key)       REFERENCES dim_user (user_key),
    CONSTRAINT fk_fe_date    FOREIGN KEY (date_key_utc)   REFERENCES dim_date (date_key),
    CONSTRAINT fk_fe_hour    FOREIGN KEY (event_hour_utc) REFERENCES dim_time (hour_key),
    CONSTRAINT fk_fe_page    FOREIGN KEY (page_key)       REFERENCES dim_page (page_key),
    CONSTRAINT fk_fe_source  FOREIGN KEY (source_key)     REFERENCES dim_traffic_source (source_key),
    CONSTRAINT fk_fe_device  FOREIGN KEY (device_key)     REFERENCES dim_device (device_key),
    CONSTRAINT ck_fe_load    CHECK (page_load_ms IS NULL OR (page_load_ms > 0 AND page_load_ms <= 15000)),
    CONSTRAINT ck_fe_scroll  CHECK (scroll_depth_pct BETWEEN 0 AND 100),
    CONSTRAINT ck_fe_rev     CHECK (revenue_usd >= 0)
);

-- -----------------------------------------------------------------------------
-- 4. ETL / VALIDATION AUDIT LOG TABLE
-- -----------------------------------------------------------------------------
CREATE TABLE etl_audit_log (
    audit_id      NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_timestamp TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP,
    check_name    VARCHAR2(100) NOT NULL,
    metric_value  VARCHAR2(100),
    expected_rule VARCHAR2(200),
    status        VARCHAR2(10)  NOT NULL,
    notes         VARCHAR2(400)
);

-- -----------------------------------------------------------------------------
-- 5. PERFORMANCE INDEXES
-- -----------------------------------------------------------------------------
CREATE INDEX idx_fs_date_bot      ON fact_sessions (date_key_utc, is_bot);
CREATE INDEX idx_fs_source_bot    ON fact_sessions (source_key, is_bot);
CREATE INDEX idx_fs_device_bot    ON fact_sessions (device_key, is_bot);
CREATE INDEX idx_fs_landing_bot   ON fact_sessions (landing_page_key, is_bot);
CREATE INDEX idx_fs_user_start    ON fact_sessions (user_key, session_start_utc);
CREATE INDEX idx_fe_session_seq   ON fact_web_events (session_id, event_seq_in_session);
CREATE INDEX idx_fe_page_bot      ON fact_web_events (page_key, is_bot);
CREATE INDEX idx_fe_date_bot      ON fact_web_events (date_key_utc, is_bot);
CREATE INDEX idx_stg_event_id     ON stg_web_events (event_id);

COMMENT ON TABLE fact_sessions IS 'One row per visitor session (30-min inactivity rule). Supports bounce, funnel, attribution, and bot analysis.';
COMMENT ON TABLE fact_web_events IS 'One row per cleaned clickstream event linked to session and star-schema dimensions.';
