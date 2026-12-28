"""Cross-verify Python sessionisation & KPI metrics against independent SQL execution (SQLite).

Demonstrates 1:1 parity between Python ETL and SQL window-function sessionisation (LAG + SUM OVER),
matching the exact logic implemented in sql/03_etl_transform.sql and sql/04_analytical_queries.sql.

Outputs:
  - reports/reconciliation_report.json
  - reports/manual_verification_20_sessions.md
"""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path
from typing import Any

from src.config import CLEAN_EVENTS_FILE, FACT_SESSIONS_FILE, REPORTS_DIR, SESSION_TIMEOUT_SECONDS


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def build_sqlite_db(events: list[dict[str, str]], sessions: list[dict[str, str]]) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row

    conn.execute("""
        CREATE TABLE clean_web_events (
            event_id TEXT PRIMARY KEY,
            session_id TEXT,
            visitor_key TEXT,
            user_id TEXT,
            client_id TEXT,
            event_timestamp_utc TEXT,
            event_timestamp_local TEXT,
            event_date_utc TEXT,
            event_date_local TEXT,
            visitor_timezone TEXT,
            tz_date_shifted INTEGER,
            event_type TEXT,
            page_path TEXT,
            channel TEXT,
            utm_source TEXT,
            utm_medium TEXT,
            utm_campaign TEXT,
            device_category TEXT,
            country_code TEXT,
            scroll_depth_pct INTEGER,
            revenue_usd REAL,
            is_bot INTEGER,
            bot_reason TEXT,
            funnel_stage_num INTEGER,
            is_entrance INTEGER,
            is_exit INTEGER
        )
    """)

    conn.executemany(
        """
        INSERT INTO clean_web_events VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
        """,
        [
            (
                e["event_id"], e["session_id"], e["visitor_key"], e["user_id"], e["client_id"],
                e["event_timestamp_utc"], e["event_timestamp_local"], e["event_date_utc"],
                e["event_date_local"], e["visitor_timezone"], int(e["tz_date_shifted"]),
                e["event_type"], e["page_path"], e["channel"], e["utm_source"], e["utm_medium"],
                e["utm_campaign"], e["device_category"], e["country_code"],
                int(e["scroll_depth_pct"]), float(e["revenue_usd"]), int(e["is_bot"]),
                e["bot_reason"], int(e["funnel_stage_num"]), int(e["is_entrance"]), int(e["is_exit"]),
            )
            for e in events
        ],
    )

    conn.execute("""
        CREATE TABLE fact_sessions (
            session_id TEXT PRIMARY KEY,
            visitor_key TEXT,
            session_date_utc TEXT,
            channel TEXT,
            device_category TEXT,
            country_code TEXT,
            landing_page_path TEXT,
            event_count INTEGER,
            session_duration_sec INTEGER,
            is_bounce INTEGER,
            is_engaged_session INTEGER,
            reached_landing INTEGER,
            reached_product INTEGER,
            reached_pricing_cart INTEGER,
            reached_checkout INTEGER,
            is_converted INTEGER,
            revenue_usd REAL,
            is_bot INTEGER,
            bot_reason TEXT,
            tz_date_shifted INTEGER
        )
    """)

    conn.executemany(
        """
        INSERT INTO fact_sessions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                s["session_id"], s["visitor_key"], s["session_date_utc"], s["channel"],
                s["device_category"], s["country_code"], s["landing_page_path"],
                int(s["event_count"]), int(s["session_duration_sec"]), int(s["is_bounce"]),
                int(s["is_engaged_session"]), int(s["reached_landing"]), int(s["reached_product"]),
                int(s["reached_pricing_cart"]), int(s["reached_checkout"]), int(s["is_converted"]),
                float(s["revenue_usd"]), int(s["is_bot"]), s["bot_reason"], int(s["tz_date_shifted"]),
            )
            for s in sessions
        ],
    )
    conn.commit()
    return conn


def run_reconciliation() -> dict[str, Any]:
    events = load_csv(CLEAN_EVENTS_FILE)
    sessions = load_csv(FACT_SESSIONS_FILE)
    conn = build_sqlite_db(events, sessions)

    # 1. INDEPENDENT SQL SESSIONISATION using LAG() + SUM() OVER ()
    # Mirrors Oracle SQL in sql/03_etl_transform.sql
    sql_sessionise = f"""
        WITH ordered_events AS (
            SELECT
                event_id,
                visitor_key,
                event_timestamp_utc,
                CAST(strftime('%s', event_timestamp_utc) AS INTEGER) AS ts_epoch,
                LAG(CAST(strftime('%s', event_timestamp_utc) AS INTEGER)) OVER (
                    PARTITION BY visitor_key
                    ORDER BY event_timestamp_utc, event_id
                ) AS prev_ts_epoch,
                funnel_stage_num,
                event_type,
                revenue_usd,
                is_bot
            FROM clean_web_events
        ),
        flagged AS (
            SELECT
                *,
                CASE
                    WHEN prev_ts_epoch IS NULL THEN 1
                    WHEN (ts_epoch - prev_ts_epoch) > {SESSION_TIMEOUT_SECONDS} THEN 1
                    ELSE 0
                END AS new_sess_flag
            FROM ordered_events
        ),
        numbered AS (
            SELECT
                *,
                SUM(new_sess_flag) OVER (
                    PARTITION BY visitor_key
                    ORDER BY event_timestamp_utc, event_id
                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                ) AS sql_sess_num
            FROM flagged
        ),
        sql_sessions AS (
            SELECT
                visitor_key || '#' || sql_sess_num AS sql_session_id,
                COUNT(*) AS ev_cnt,
                CASE WHEN COUNT(*) = 1 THEN 1 ELSE 0 END AS is_bounce,
                MAX(CASE WHEN is_bot = 1 THEN 1 ELSE 0 END) AS is_bot,
                MAX(CASE WHEN funnel_stage_num = 1 THEN 1 ELSE 0 END) AS s1_landing,
                MAX(CASE WHEN funnel_stage_num = 2 THEN 1 ELSE 0 END) AS s2_product,
                MAX(CASE WHEN funnel_stage_num = 3 THEN 1 ELSE 0 END) AS s3_pricing,
                MAX(CASE WHEN funnel_stage_num = 4 THEN 1 ELSE 0 END) AS s4_checkout,
                MAX(CASE WHEN funnel_stage_num = 5 OR event_type IN ('purchase', 'generate_lead') THEN 1 ELSE 0 END) AS s5_convert,
                ROUND(SUM(revenue_usd), 2) AS rev
            FROM numbered
            GROUP BY visitor_key, sql_sess_num
        )
        SELECT
            COUNT(*) AS total_sessions,
            SUM(CASE WHEN is_bot = 0 THEN 1 ELSE 0 END) AS human_sessions,
            SUM(CASE WHEN is_bot = 1 THEN 1 ELSE 0 END) AS bot_sessions,
            SUM(CASE WHEN is_bot = 0 AND is_bounce = 1 THEN 1 ELSE 0 END) AS human_bounces,
            SUM(CASE WHEN is_bot = 0 AND s2_product = 1 THEN 1 ELSE 0 END) AS human_s2_product,
            SUM(CASE WHEN is_bot = 0 AND s3_pricing = 1 THEN 1 ELSE 0 END) AS human_s3_pricing,
            SUM(CASE WHEN is_bot = 0 AND s4_checkout = 1 THEN 1 ELSE 0 END) AS human_s4_checkout,
            SUM(CASE WHEN is_bot = 0 AND s5_convert = 1 THEN 1 ELSE 0 END) AS human_s5_convert,
            ROUND(SUM(CASE WHEN is_bot = 0 THEN rev ELSE 0 END), 2) AS human_revenue
        FROM sql_sessions
    """
    sql_res = dict(conn.execute(sql_sessionise).fetchone())

    # 2. Python totals from fact_sessions.csv
    human_sess = [s for s in sessions if s["is_bot"] == "0"]
    bot_sess = [s for s in sessions if s["is_bot"] == "1"]
    py_res = {
        "total_sessions": len(sessions),
        "human_sessions": len(human_sess),
        "bot_sessions": len(bot_sess),
        "human_bounces": sum(int(s["is_bounce"]) for s in human_sess),
        "human_s2_product": sum(int(s["reached_product"]) for s in human_sess),
        "human_s3_pricing": sum(int(s["reached_pricing_cart"]) for s in human_sess),
        "human_s4_checkout": sum(int(s["reached_checkout"]) for s in human_sess),
        "human_s5_convert": sum(int(s["is_converted"]) for s in human_sess),
        "human_revenue": round(sum(float(s["revenue_usd"]) for s in human_sess), 2),
    }

    checks = []
    all_passed = True
    for metric in py_res:
        pv = py_res[metric]
        sv = sql_res[metric]
        diff = round(float(pv) - float(sv), 4)
        passed = abs(diff) < 0.001
        if not passed:
            all_passed = False
        checks.append({
            "metric": metric,
            "python_value": pv,
            "sql_window_value": sv,
            "difference": diff,
            "status": "PASS" if passed else "FAIL",
        })

    # 3. Additional SQL vs Fact table checks (Top 5 pages & Channel bounce rates)
    sql_channels = [
        dict(r)
        for r in conn.execute("""
            SELECT
                channel,
                COUNT(*) AS sessions,
                SUM(is_bounce) AS bounces,
                ROUND(100.0 * SUM(is_bounce) / COUNT(*), 2) AS bounce_rate_pct,
                SUM(is_converted) AS conversions,
                ROUND(SUM(revenue_usd), 2) AS revenue_usd
            FROM fact_sessions
            WHERE is_bot = 0
            GROUP BY channel
            ORDER BY sessions DESC
        """).fetchall()
    ]

    sql_top_pages = [
        dict(r)
        for r in conn.execute("""
            SELECT
                page_path,
                COUNT(*) AS pageviews,
                COUNT(DISTINCT visitor_key) AS unique_visitors,
                SUM(is_entrance) AS entrances,
                SUM(is_exit) AS exits
            FROM clean_web_events
            WHERE is_bot = 0
            GROUP BY page_path
            ORDER BY pageviews DESC
            LIMIT 10
        """).fetchall()
    ]

    # 4. Build manual verification markdown for 20 sample users (12 deterministic fixtures + 8 regular users)
    fixture_visitors = [f"USR-FIX-{i:02d}" for i in range(1, 11)] + ["USR-FIX-11", "ANON::CLI-FIX-12"]
    extra_visitors = [
        r["visitor_key"]
        for r in conn.execute("""
            SELECT visitor_key
            FROM fact_sessions
            WHERE visitor_key NOT LIKE '%FIX%'
            GROUP BY visitor_key
            ORDER BY MAX(is_converted) DESC, COUNT(*) DESC, visitor_key
            LIMIT 8
        """).fetchall()
    ]
    sample_20 = fixture_visitors + extra_visitors

    md_lines = [
        "# Manual Verification Report — 20 Sample Visitors & Sessions",
        "",
        "This report provides an event-by-event hand-check trace for **20 visitors** (12 deliberate edge-case test fixtures + 8 sampled production visitors) so reviewers can manually verify session counts, 30-minute inactivity splits, timezone date crossings, bot detection, bounce flags, and conversion funnel stages.",
        "",
        "## Python vs. SQL Reconciliation Summary",
        "",
        "| Metric | Python ETL (`fact_sessions.csv`) | Independent SQL (`LAG` + `SUM OVER`) | Difference | Status |",
        "|---|---:|---:|---:|:---:|",
    ]
    for c in checks:
        md_lines.append(
            f"| `{c['metric']}` | {c['python_value']:,} | {c['sql_window_value']:,} | {c['difference']} | **{c['status']}** |"
        )

    md_lines += [
        "",
        f"**Overall Reconciliation Status:** {'PASS — 0.00% discrepancy across all metrics.' if all_passed else 'FAIL — discrepancies detected.'}",
        "",
        "---",
        "",
        "## Event-by-Event Hand Check (20 Visitors)",
        "",
    ]

    notes_map = {
        "USR-FIX-01": "IST (+05:30) midnight crossing: `2026-08-15 01:15+05:30` = `2026-08-14 19:45Z`. Must remain **1 session**.",
        "USR-FIX-02": "PDT (-07:00) late-night crossing: `2026-08-14 22:50-07:00` = `2026-08-15 05:50Z`. Must remain **1 session**.",
        "USR-FIX-03": "31-minute inactivity gap between `10:10Z` and `10:41Z`. Must split into **exactly 2 sessions**.",
        "USR-FIX-04": "Exact 30-minute (1800s) boundary gap. Rule is `gap > 1800s` → stays **1 session**.",
        "USR-FIX-05": "Single-page quick exit (`scroll = 18%`). Classic bounce = **1**, Engaged = **0**.",
        "USR-FIX-06": "Single-page deep reader (`scroll = 88%`). Classic bounce = **1**, Engaged (GA4-style) = **1**.",
        "USR-FIX-07": "Full 5-stage conversion funnel (`/landing` → `/products` → `/pricing` → `/cart` → `/checkout` → `/order-confirmation`, `$1,499`).",
        "USR-FIX-08": "Known crawler (`Googlebot`). Flagged `is_bot = 1`, `bot_reason = known_bot_ua`.",
        "USR-FIX-09": "Disguised Chrome UA firing 15 requests in 3 seconds. Flagged `is_bot = 1`, `bot_reason = high_frequency_burst`.",
        "USR-FIX-10": "Security probe hitting `/.env` and `/wp-login.php`. Flagged `is_bot = 1`, `bot_reason = suspicious_path`.",
        "USR-FIX-11": "Injected duplicate `event_id = EVT-FIX-DUP-001` + dirty uppercase HTTP URL. Deduplicated to **1 event / 1 session**.",
        "ANON::CLI-FIX-12": "Missing `user_id` (fallback to `ANON::CLI-FIX-12`) + corrupt negative `page_load_ms = -250` cleaned to null.",
    }

    for idx, vkey in enumerate(sample_20, start=1):
        v_events = conn.execute(
            """
            SELECT event_id, session_id, event_timestamp_utc, event_timestamp_local,
                   visitor_timezone, page_path, event_type, funnel_stage_num,
                   scroll_depth_pct, revenue_usd, is_bot, bot_reason
            FROM clean_web_events
            WHERE visitor_key = ?
            ORDER BY event_timestamp_utc, event_id
            """,
            (vkey,),
        ).fetchall()
        v_sessions = conn.execute(
            """
            SELECT session_id, event_count, session_duration_sec, is_bounce,
                   is_engaged_session, is_converted, revenue_usd, is_bot, bot_reason, tz_date_shifted
            FROM fact_sessions
            WHERE visitor_key = ?
            ORDER BY session_id
            """,
            (vkey,),
        ).fetchall()

        md_lines.append(f"### {idx}. `{vkey}` — {len(v_sessions)} session(s), {len(v_events)} clean event(s)")
        if vkey in notes_map:
            md_lines.append(f"> **Test Focus:** {notes_map[vkey]}")
            md_lines.append("")
        md_lines.append("| Session | UTC Timestamp | Local Timestamp | TZ | Page Path | Type | Stage | Scroll | Rev | Bot |")
        md_lines.append("|---|---|---|---|---|---|---:|---:|---:|---|")
        for ev in v_events:
            md_lines.append(
                f"| `{ev['session_id']}` | `{ev['event_timestamp_utc']}` | `{ev['event_timestamp_local']}` | "
                f"`{ev['visitor_timezone']}` | `{ev['page_path']}` | {ev['event_type']} | "
                f"{ev['funnel_stage_num']} | {ev['scroll_depth_pct']}% | ${ev['revenue_usd']:.2f} | "
                f"{'YES (' + ev['bot_reason'] + ')' if ev['is_bot'] else 'No'} |"
            )
        sess_summary = "; ".join(
            f"`{s['session_id']}`: hits={s['event_count']}, dur={s['session_duration_sec']}s, "
            f"bounce={s['is_bounce']}, engaged={s['is_engaged_session']}, conv={s['is_converted']}, "
            f"rev=${s['revenue_usd']:.2f}, tz_shift={s['tz_date_shifted']}"
            for s in v_sessions
        )
        md_lines.append("")
        md_lines.append(f"**Session Result:** {sess_summary}")
        md_lines.append("")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "overall_status": "PASS" if all_passed else "FAIL",
        "reconciliation_checks": checks,
        "channel_summary_sql": sql_channels,
        "top_10_pages_sql": sql_top_pages,
        "sampled_visitors_count": len(sample_20),
    }
    (REPORTS_DIR / "reconciliation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (REPORTS_DIR / "manual_verification_20_sessions.md").write_text("\n".join(md_lines), encoding="utf-8")

    conn.close()
    return report


def main() -> None:
    report = run_reconciliation()
    print(f"Reconciliation status: {report['overall_status']}")
    for c in report["reconciliation_checks"]:
        print(f"  [{c['status']}] {c['metric']:<20} Python={c['python_value']:<10} SQL={c['sql_window_value']}")


if __name__ == "__main__":
    main()
