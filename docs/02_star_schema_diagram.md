# Star-Schema & ER Data Model

This warehouse follows a **Kimball Dimensional Star Schema** centred on two complementary fact tables:
- **`fact_sessions`** (session grain — 30-min inactivity rule) for fast bounce, attribution, funnel, and KPI reporting.
- **`fact_web_events`** (event grain — one row per cleaned clickstream hit) for page-level exits, scroll depth, latency, and sequence analysis.

![Star Schema Diagram](star_schema.svg)

## Mermaid ER / Star-Schema Diagram

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SESSIONS : "date_key_utc"
    DIM_TIME ||--o{ FACT_SESSIONS : "session_hour_utc"
    DIM_USER ||--o{ FACT_SESSIONS : "user_key"
    DIM_TRAFFIC_SOURCE ||--o{ FACT_SESSIONS : "source_key"
    DIM_DEVICE ||--o{ FACT_SESSIONS : "device_key"
    DIM_PAGE ||--o{ FACT_SESSIONS : "landing_page_key / exit_page_key"
    FACT_SESSIONS ||--o{ FACT_WEB_EVENTS : "session_id"
    DIM_PAGE ||--o{ FACT_WEB_EVENTS : "page_key"

    FACT_SESSIONS {
        varchar session_id PK
        int user_key FK
        int date_key_utc FK
        int session_hour_utc FK
        int session_hour_local
        int source_key FK
        int device_key FK
        int landing_page_key FK
        int exit_page_key FK
        int event_count
        int session_duration_sec
        int is_bounce
        int is_engaged_session
        int reached_product
        int reached_pricing_cart
        int reached_checkout
        int is_converted
        decimal revenue_usd
        int is_bot
        varchar bot_reason
        int tz_date_shifted
    }

    FACT_WEB_EVENTS {
        varchar event_id PK
        varchar session_id FK
        int page_key FK
        int event_seq_in_session
        timestamp event_timestamp_utc
        varchar event_timestamp_local
        varchar visitor_timezone
        varchar event_type
        int is_entrance
        int is_exit
        int page_load_ms
        int scroll_depth_pct
        decimal revenue_usd
        int is_bot
    }

    DIM_DATE {
        int date_key PK
        date full_date
        int year
        varchar quarter
        int month_num
        varchar month_name
        varchar day_of_week_name
        int is_weekend
    }

    DIM_TIME {
        int hour_key PK
        varchar hour_24
        varchar hour_12_label
        varchar day_period
    }

    DIM_PAGE {
        int page_key PK
        varchar page_path UK
        varchar page_title
        varchar page_category
        int funnel_stage_num
        varchar funnel_stage_name
    }

    DIM_TRAFFIC_SOURCE {
        int source_key PK
        varchar channel
        varchar utm_source
        varchar utm_medium
        varchar utm_campaign
    }

    DIM_DEVICE {
        int device_key PK
        varchar device_category
        varchar os_name
        varchar browser_name
    }

    DIM_USER {
        int user_key PK
        varchar visitor_key UK
        varchar user_id
        varchar client_id
        int is_identified_user
        int is_bot
        date first_seen_date_utc
        date last_seen_date_utc
        varchar primary_timezone
        decimal lifetime_revenue_usd
    }
```

## Design Choices
1. **Dual Timezone Attributes:** Both `UTC` (for deterministic ordering, sessionisation, and joins) and `local` time (for UX peak-hour heatmaps) are stored explicitly.
2. **Role-Playing `dim_page`:** `fact_sessions` links to `dim_page` twice (`landing_page_key` active, `exit_page_key` inactive in Power BI) to compute entry/exit attribution without duplicating the dimension table.
3. **Bot Isolation Flag:** Bots are retained in the warehouse with `is_bot = 1` and `bot_reason` (rather than deleted) so security/audit teams can inspect bot volume while executive views default to `is_bot = 0`.
