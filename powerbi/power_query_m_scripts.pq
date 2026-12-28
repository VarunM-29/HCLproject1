// =============================================================================
// Project 28: Website Traffic and User Behaviour Analysis
// File      : powerbi/power_query_m_scripts.pq
// Purpose   : Power Query M scripts to import processed star-schema CSVs from
//             data/powerbi/. Update DataFolderPath parameter to your local path.
// =============================================================================

// Parameter: DataFolderPath (text)
// Example (Windows): "<path-to-cloned-repo>\data\powerbi\"
// Example (macOS/Linux): "<path-to-cloned-repo>/data/powerbi/"

// 1. fact_sessions
let
    Source = Csv.Document(
        File.Contents(DataFolderPath & "fact_sessions.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"session_id", type text},
        {"user_key", Int64.Type},
        {"session_number_for_user", Int64.Type},
        {"is_returning_visitor", Int64.Type},
        {"date_key_utc", Int64.Type},
        {"session_date_utc", type date},
        {"session_date_local", type date},
        {"session_hour_utc", Int64.Type},
        {"session_hour_local", Int64.Type},
        {"tz_date_shifted", Int64.Type},
        {"source_key", Int64.Type},
        {"device_key", Int64.Type},
        {"landing_page_key", Int64.Type},
        {"exit_page_key", Int64.Type},
        {"event_count", Int64.Type},
        {"page_view_count", Int64.Type},
        {"session_duration_sec", Int64.Type},
        {"avg_page_load_ms", type number},
        {"max_scroll_depth_pct", Int64.Type},
        {"is_bounce", Int64.Type},
        {"is_engaged_session", Int64.Type},
        {"reached_landing", Int64.Type},
        {"reached_product", Int64.Type},
        {"reached_pricing_cart", Int64.Type},
        {"reached_checkout", Int64.Type},
        {"is_converted", Int64.Type},
        {"max_funnel_stage", Int64.Type},
        {"revenue_usd", Currency.Type},
        {"is_bot", Int64.Type},
        {"bot_reason", type text}
    }),
    AddVisitorType = Table.AddColumn(Typed, "visitor_type", each if [is_returning_visitor] = 1 then "Returning" else "New", type text),
    AddTrafficLabel = Table.AddColumn(AddVisitorType, "traffic_class", each if [is_bot] = 1 then "Bot" else "Human", type text)
in
    AddTrafficLabel

// 2. dim_date
let
    Source = Csv.Document(File.Contents(DataFolderPath & "dim_date.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"date_key", Int64.Type},
        {"full_date", type date},
        {"year", Int64.Type},
        {"month_num", Int64.Type},
        {"week_of_year", Int64.Type},
        {"day_of_month", Int64.Type},
        {"day_of_week_num", Int64.Type},
        {"is_weekend", Int64.Type}
    })
in
    Typed
