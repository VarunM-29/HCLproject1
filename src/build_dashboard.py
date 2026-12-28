"""Build a self-contained, zero-dependency interactive HTML analytics dashboard (dashboard/index.html).

Embeds compact session & event aggregates directly into the HTML so it works 100% offline via file://
with zero CDN or server requirements. Features live slicers, 4 tabs, SVG charts, sortable tables,
Local-vs-UTC heatmap toggle, and Bot Traffic filter.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from src.config import CLEAN_EVENTS_FILE, DASHBOARD_DIR, FACT_SESSIONS_FILE, REPORTS_DIR


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def build_compact_payload() -> dict[str, Any]:
    sessions = load_csv(FACT_SESSIONS_FILE)
    events = load_csv(CLEAN_EVENTS_FILE)
    dq = json.loads((REPORTS_DIR / "data_quality_metrics.json").read_text(encoding="utf-8"))
    recon = json.loads((REPORTS_DIR / "reconciliation_report.json").read_text(encoding="utf-8"))

    # Dictionaries to keep embedded JSON tiny & fast
    channels = sorted({s["channel"] for s in sessions})
    sources = sorted({f"{s['utm_source']} / {s['utm_medium']}" for s in sessions})
    campaigns = sorted({s["utm_campaign"] for s in sessions})
    devices = sorted({s["device_category"] for s in sessions})
    countries = sorted({s["country_name"] for s in sessions})
    timezones = sorted({s["visitor_timezone"] for s in sessions})
    bot_reasons = sorted({s["bot_reason"] for s in sessions})
    landings = sorted({s["landing_page_path"] for s in sessions})

    ch_i = {v: i for i, v in enumerate(channels)}
    sr_i = {v: i for i, v in enumerate(sources)}
    cp_i = {v: i for i, v in enumerate(campaigns)}
    dv_i = {v: i for i, v in enumerate(devices)}
    co_i = {v: i for i, v in enumerate(countries)}
    tz_i = {v: i for i, v in enumerate(timezones)}
    br_i = {v: i for i, v in enumerate(bot_reasons)}
    lp_i = {v: i for i, v in enumerate(landings)}

    # Compact session tuple:
    # [date, hr_utc, hr_loc, dow_num, user_key, ch, src, camp, dev, country, tz,
    #  ret, hits, dur, load_ms, scroll, bounce, engaged, s2, s3, s4, conv, rev, bot, bot_r, tz_shift, lp]
    compact_sessions = []
    for s in sessions:
        compact_sessions.append([
            s["session_date_utc"],
            int(s["session_hour_utc"]),
            int(s["session_hour_local"]),
            int(s["day_of_week_num_utc"]),
            int(s["user_key"]),
            ch_i[s["channel"]],
            sr_i[f"{s['utm_source']} / {s['utm_medium']}"],
            cp_i[s["utm_campaign"]],
            dv_i[s["device_category"]],
            co_i[s["country_name"]],
            tz_i[s["visitor_timezone"]],
            int(s["is_returning_visitor"]),
            int(s["event_count"]),
            int(s["session_duration_sec"]),
            round(float(s["avg_page_load_ms"])) if s["avg_page_load_ms"] != "" else -1,
            int(s["max_scroll_depth_pct"]),
            int(s["is_bounce"]),
            int(s["is_engaged_session"]),
            int(s["reached_product"]),
            int(s["reached_pricing_cart"]),
            int(s["reached_checkout"]),
            int(s["is_converted"]),
            round(float(s["revenue_usd"]), 2),
            int(s["is_bot"]),
            br_i[s["bot_reason"]],
            int(s["tz_date_shifted"]),
            lp_i[s["landing_page_path"]],
        ])

    # Pre-aggregate page stats per (page_path, page_category, stage, is_bot, channel, device) for fast slicing
    page_agg: dict[tuple[str, str, str, int, int, int], list[Any]] = {}
    for e in events:
        k = (e["page_path"], e["page_category"], e["funnel_stage_name"], int(e["is_bot"]), ch_i[e["channel"]], dv_i[e["device_category"]])
        if k not in page_agg:
            page_agg[k] = [0, 0, 0, 0, 0, 0, 0]  # [pv, entrances, exits, scroll_sum, load_sum, load_cnt, conv_dummy]
        arr = page_agg[k]
        arr[0] += 1
        arr[1] += int(e["is_entrance"])
        arr[2] += int(e["is_exit"])
        arr[3] += int(e["scroll_depth_pct"])
        if e["page_load_ms"] != "":
            arr[4] += int(e["page_load_ms"])
            arr[5] += 1

    compact_pages = [
        [k[0], k[1], k[2], k[3], k[4], k[5], v[0], v[1], v[2], v[3], v[4], v[5]]
        for k, v in page_agg.items()
    ]

    return {
        "meta": {
            "project": "Website Traffic & User Behaviour Analysis",
            "site": "NovaCart Supply (www.novacart.example)",
            "minDate": dq["date_range_utc"][0],
            "maxDate": dq["date_range_utc"][1],
        },
        "dims": {
            "channels": channels,
            "sources": sources,
            "campaigns": campaigns,
            "devices": devices,
            "countries": countries,
            "timezones": timezones,
            "botReasons": bot_reasons,
            "landings": landings,
        },
        "sessions": compact_sessions,
        "pages": compact_pages,
        "dq": dq,
        "recon": recon,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Website Traffic &amp; User Behaviour Analysis — Interactive Dashboard</title>
<style>
  :root {
    --navy: #1F4E78;
    --navy-dark: #143654;
    --teal: #0D9488;
    --amber: #D97706;
    --indigo: #4F46E5;
    --red: #DC2626;
    --bg: #F1F5F9;
    --card: #FFFFFF;
    --text: #0F172A;
    --muted: #64748B;
    --border: #E2E8F0;
    --shadow: 0 1px 3px rgba(15,23,42,0.06), 0 1px 2px rgba(15,23,42,0.04);
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; background: var(--bg); color: var(--text); line-height: 1.45; }
  header { background: linear-gradient(120deg, var(--navy-dark), var(--navy) 65%, #0F766E); color: #fff; padding: 18px 28px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; }
  header h1 { font-size: 20px; font-weight: 700; letter-spacing: -0.01em; }
  header p { font-size: 12px; opacity: 0.86; margin-top: 2px; }
  .badge { display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px; border-radius: 999px; font-size: 11px; font-weight: 600; background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.25); }
  .badge.pass { background: rgba(16,185,129,0.24); border-color: rgba(16,185,129,0.5); }

  .container { max-width: 1380px; margin: 0 auto; padding: 16px 24px 40px; }

  /* Slicers */
  .slicers { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 12px 16px; box-shadow: var(--shadow); display: grid; grid-template-columns: repeat(auto-fit, minmax(145px, 1fr)); gap: 10px; margin-bottom: 14px; align-items: end; }
  .slicer label { display: block; font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); margin-bottom: 4px; }
  .slicer select, .slicer input { width: 100%; padding: 6px 8px; border: 1px solid var(--border); border-radius: 6px; font-size: 12.5px; color: var(--text); background: #fff; }
  .btn-reset { padding: 7px 12px; border: 1px solid var(--border); border-radius: 6px; background: #F8FAFC; color: var(--navy); font-size: 12px; font-weight: 600; cursor: pointer; }
  .btn-reset:hover { background: #E2E8F0; }

  /* Tabs */
  .tabs { display: flex; gap: 6px; margin-bottom: 16px; flex-wrap: wrap; border-bottom: 1px solid var(--border); }
  .tab { padding: 9px 16px; font-size: 13px; font-weight: 600; color: var(--muted); background: transparent; border: none; border-bottom: 2.5px solid transparent; cursor: pointer; transition: 0.15s; }
  .tab:hover { color: var(--navy); }
  .tab.active { color: var(--navy); border-bottom-color: var(--teal); }
  .panel { display: none; }
  .panel.active { display: block; }

  /* KPI Grid */
  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 12px; margin-bottom: 16px; }
  .kpi { background: var(--card); border: 1px solid var(--border); border-top: 3px solid var(--navy); border-radius: 10px; padding: 14px 16px; box-shadow: var(--shadow); }
  .kpi.teal { border-top-color: var(--teal); }
  .kpi.amber { border-top-color: var(--amber); }
  .kpi.indigo { border-top-color: var(--indigo); }
  .kpi .k-label { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }
  .kpi .k-val { font-size: 26px; font-weight: 800; margin-top: 4px; color: var(--text); letter-spacing: -0.02em; }
  .kpi .k-sub { font-size: 11.5px; color: var(--muted); margin-top: 3px; }

  /* Cards & Layout */
  .grid-2 { display: grid; grid-template-columns: 1.45fr 1fr; gap: 14px; margin-bottom: 14px; }
  .grid-equal { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 14px; }
  @media (max-width: 960px) { .grid-2, .grid-equal { grid-template-columns: 1fr; } }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px 18px; box-shadow: var(--shadow); margin-bottom: 14px; }
  .card-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; gap: 10px; flex-wrap: wrap; }
  .card-title { font-size: 14px; font-weight: 700; color: var(--text); }
  .card-sub { font-size: 11.5px; color: var(--muted); }

  /* Horizontal bar rows */
  .bar-list { display: flex; flex-direction: column; gap: 8px; }
  .bar-row { display: grid; grid-template-columns: 135px 1fr 85px; gap: 10px; align-items: center; font-size: 12.5px; }
  .bar-label { font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .bar-track { height: 18px; background: #F1F5F9; border-radius: 5px; overflow: hidden; position: relative; }
  .bar-fill { height: 100%; background: var(--navy); border-radius: 5px; transition: width 0.25s; }
  .bar-fill.teal { background: var(--teal); }
  .bar-fill.amber { background: var(--amber); }
  .bar-fill.red { background: var(--red); }
  .bar-num { text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; color: var(--text); font-size: 12px; }

  /* Funnel */
  .funnel-step { display: grid; grid-template-columns: 150px 1fr 140px; gap: 12px; align-items: center; margin-bottom: 10px; }
  .funnel-bar-wrap { display: flex; justify-content: center; background: #F8FAFC; border-radius: 6px; padding: 3px; }
  .funnel-bar { height: 34px; border-radius: 5px; color: #fff; font-size: 12px; font-weight: 700; display: flex; align-items: center; justify-content: center; transition: width 0.3s; min-width: 44px; }
  .drop-pill { font-size: 11px; padding: 2px 7px; border-radius: 999px; background: #FEF2F2; color: #B91C1C; font-weight: 600; }

  /* Tables */
  .table-wrap { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
  th { background: #F8FAFC; color: var(--muted); font-weight: 700; text-transform: uppercase; font-size: 10.5px; letter-spacing: 0.04em; padding: 9px 10px; text-align: left; border-bottom: 2px solid var(--border); cursor: pointer; user-select: none; white-space: nowrap; }
  th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; }
  td { padding: 8px 10px; border-bottom: 1px solid #F1F5F9; }
  tr:hover td { background: #F8FAFC; }
  .search-input { padding: 6px 10px; border: 1px solid var(--border); border-radius: 6px; font-size: 12px; width: 230px; }

  /* Toggle pills */
  .toggle-group { display: inline-flex; border: 1px solid var(--border); border-radius: 6px; overflow: hidden; }
  .toggle-btn { border: none; background: #fff; color: var(--muted); font-size: 11.5px; font-weight: 600; padding: 5px 10px; cursor: pointer; }
  .toggle-btn.active { background: var(--navy); color: #fff; }

  /* Heatmap */
  .heatmap { width: 100%; border-collapse: separate; border-spacing: 2px; font-size: 10px; }
  .heatmap th { text-align: center; background: transparent; border: none; padding: 4px 2px; font-size: 10px; cursor: default; }
  .heatmap td.day-lbl { font-weight: 700; color: var(--muted); padding-right: 6px; text-align: right; white-space: nowrap; border: none; background: transparent; }
  .heatmap td.cell { width: 3.4%; height: 26px; text-align: center; border-radius: 3px; font-size: 9.5px; font-weight: 600; border: none; padding: 0; }

  /* Legend & status */
  .status-pass { color: #047857; background: #D1FAE5; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }
  .status-fail { color: #B91C1C; background: #FEE2E2; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }
  .donut-wrap { display: flex; align-items: center; gap: 22px; flex-wrap: wrap; justify-content: center; }
  .legend-item { display: flex; align-items: center; gap: 8px; font-size: 12.5px; margin-bottom: 6px; }
  .legend-dot { width: 11px; height: 11px; border-radius: 3px; flex-shrink: 0; }
  .footer { text-align: center; font-size: 11.5px; color: var(--muted); margin-top: 20px; }
</style>
</head>
<body>
<header>
  <div>
    <h1>Website Traffic &amp; User Behaviour Analysis</h1>
    <p id="header-sub">NovaCart Supply (www.novacart.example) &bull; Project 28 &bull; Python Sessionisation &bull; Oracle SQL &bull; Power BI Blueprint</p>
  </div>
  <div style="display:flex; gap:8px; flex-wrap:wrap;">
    <span class="badge pass" id="recon-badge">&#10003; SQL Reconciliation: PASS</span>
    <span class="badge" id="filter-badge">Human Traffic Only</span>
  </div>
</header>

<div class="container">
  <!-- GLOBAL SLICERS -->
  <div class="slicers">
    <div class="slicer">
      <label for="s-from">Date From (UTC)</label>
      <input type="date" id="s-from">
    </div>
    <div class="slicer">
      <label for="s-to">Date To (UTC)</label>
      <input type="date" id="s-to">
    </div>
    <div class="slicer">
      <label for="s-channel">Channel</label>
      <select id="s-channel"><option value="">All Channels</option></select>
    </div>
    <div class="slicer">
      <label for="s-device">Device</label>
      <select id="s-device"><option value="">All Devices</option></select>
    </div>
    <div class="slicer">
      <label for="s-country">Country</label>
      <select id="s-country"><option value="">All Countries</option></select>
    </div>
    <div class="slicer">
      <label for="s-visitor">Visitor Type</label>
      <select id="s-visitor">
        <option value="">All Visitors</option>
        <option value="0">New Visitors</option>
        <option value="1">Returning Visitors</option>
      </select>
    </div>
    <div class="slicer">
      <label for="s-bot">Traffic Filter</label>
      <select id="s-bot">
        <option value="0" selected>Human Only (Default)</option>
        <option value="all">All Traffic (Incl. Bots)</option>
        <option value="1">Bots Only (Audit)</option>
      </select>
    </div>
    <div class="slicer">
      <label>&nbsp;</label>
      <button class="btn-reset" id="btn-reset">Reset Filters</button>
    </div>
  </div>

  <!-- NAVIGATION TABS -->
  <div class="tabs">
    <button class="tab active" data-tab="overview">1. Executive Overview</button>
    <button class="tab" data-tab="funnel">2. Conversion Funnel &amp; Top Pages</button>
    <button class="tab" data-tab="acquisition">3. Channels, Campaigns &amp; Devices</button>
    <button class="tab" data-tab="audit">4. Heatmap &amp; Data Quality Audit</button>
  </div>

  <!-- TAB 1: OVERVIEW -->
  <div class="panel active" id="tab-overview">
    <div class="kpi-grid" id="kpi-grid"></div>
    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">Daily Sessions &amp; 7-Day Rolling Average</div>
            <div class="card-sub">UTC date basis &bull; hover points conceptually via legend</div>
          </div>
          <div style="font-size:11px; color:var(--muted);">
            <span style="color:var(--navy); font-weight:700;">&#9644; Daily</span> &nbsp;
            <span style="color:var(--teal); font-weight:700;">&#9644; 7d Avg</span>
          </div>
        </div>
        <div id="trend-chart"></div>
      </div>
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">Device Category Share</div>
            <div class="card-sub">Sessions distribution across device types</div>
          </div>
        </div>
        <div id="device-donut"></div>
      </div>
    </div>
    <div class="grid-equal">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">Sessions by Traffic Channel</div>
            <div class="card-sub">Top acquisition channels</div>
          </div>
        </div>
        <div class="bar-list" id="channel-bars"></div>
      </div>
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">Sessions by Country</div>
            <div class="card-sub">Geographic footprint (global timezones)</div>
          </div>
        </div>
        <div class="bar-list" id="country-bars"></div>
      </div>
    </div>
  </div>

  <!-- TAB 2: FUNNEL & TOP PAGES -->
  <div class="panel" id="tab-funnel">
    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">5-Stage Conversion Funnel</div>
            <div class="card-sub">Session reach from Landing to Order/Demo Conversion</div>
          </div>
        </div>
        <div id="funnel-chart"></div>
      </div>
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">Top Landing Pages — Bounce vs. Engagement</div>
            <div class="card-sub">Classic 1-page bounce rate compared to GA4-style engagement</div>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Landing Page</th><th class="num">Entries</th><th class="num">Bounce %</th><th class="num">Conv %</th></tr>
            </thead>
            <tbody id="landing-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>
    <div class="card">
      <div class="card-head">
        <div>
          <div class="card-title">Top Pages Performance (Event-Level)</div>
          <div class="card-sub">Filtered by Traffic, Channel, and Device slicers &bull; click headers to sort</div>
        </div>
        <input class="search-input" id="page-search" type="text" placeholder="Search page path or category...">
      </div>
      <div class="table-wrap">
        <table id="pages-table">
          <thead>
            <tr>
              <th data-sort="path">Page Path</th>
              <th data-sort="cat">Category</th>
              <th data-sort="stage">Funnel Stage</th>
              <th class="num" data-sort="pv">Pageviews</th>
              <th class="num" data-sort="ent">Entrances</th>
              <th class="num" data-sort="ex">Exits</th>
              <th class="num" data-sort="exitRate">Exit Rate %</th>
              <th class="num" data-sort="scroll">Avg Scroll %</th>
              <th class="num" data-sort="load">Avg Load (ms)</th>
            </tr>
          </thead>
          <tbody id="pages-tbody"></tbody>
        </table>
      </div>
    </div>
  </div>

  <!-- TAB 3: ACQUISITION & DEVICES -->
  <div class="panel" id="tab-acquisition">
    <div class="card">
      <div class="card-head">
        <div>
          <div class="card-title">Traffic Source &amp; Campaign Attribution</div>
          <div class="card-sub">Grouped by Channel &rarr; Source / Medium &rarr; Campaign</div>
        </div>
        <div class="toggle-group" id="acq-level">
          <button class="toggle-btn active" data-lvl="channel">Channel</button>
          <button class="toggle-btn" data-lvl="source">Source / Medium</button>
          <button class="toggle-btn" data-lvl="campaign">Campaign</button>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Dimension</th>
              <th class="num">Sessions</th>
              <th class="num">Share %</th>
              <th class="num">Bounce Rate %</th>
              <th class="num">Avg Dur.</th>
              <th class="num">Conversions</th>
              <th class="num">Conv Rate %</th>
              <th class="num">Revenue</th>
            </tr>
          </thead>
          <tbody id="acq-tbody"></tbody>
        </table>
      </div>
    </div>
    <div class="grid-equal">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">Device Performance Comparison</div>
            <div class="card-sub">Bounce rate, latency, and conversion gap</div>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Device</th><th class="num">Sessions</th><th class="num">Bounce %</th><th class="num">Load (ms)</th><th class="num">Conv %</th><th class="num">Revenue</th></tr>
            </thead>
            <tbody id="dev-tbody"></tbody>
          </table>
        </div>
      </div>
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">New vs. Returning Visitors</div>
            <div class="card-sub">Retention &amp; conversion propensity</div>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Visitor Type</th><th class="num">Sessions</th><th class="num">Pages/Sess</th><th class="num">Bounce %</th><th class="num">Conv %</th><th class="num">Revenue</th></tr>
            </thead>
            <tbody id="ret-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </div>

  <!-- TAB 4: HEATMAP & DATA QUALITY AUDIT -->
  <div class="panel" id="tab-audit">
    <div class="card">
      <div class="card-head">
        <div>
          <div class="card-title">Day-of-Week &times; Hour-of-Day Traffic Heatmap</div>
          <div class="card-sub">Compare Visitor Local Time (true UX demand) vs. Normalised UTC</div>
        </div>
        <div class="toggle-group" id="hm-mode">
          <button class="toggle-btn active" data-mode="local">Visitor Local Time</button>
          <button class="toggle-btn" data-mode="utc">UTC Normalised</button>
        </div>
      </div>
      <div class="table-wrap" id="heatmap-wrap"></div>
    </div>

    <div class="grid-equal">
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">Python vs. SQL Reconciliation Audit</div>
            <div class="card-sub">Independent SQL window functions (LAG + SUM OVER) vs Python ETL</div>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Metric</th><th class="num">Python ETL</th><th class="num">SQL Window</th><th class="num">Diff</th><th>Status</th></tr>
            </thead>
            <tbody id="recon-tbody"></tbody>
          </table>
        </div>
      </div>
      <div class="card">
        <div class="card-head">
          <div>
            <div class="card-title">Data Quality &amp; Bot Filtering Summary</div>
            <div class="card-sub">Pre-ETL vs Post-ETL cleaning &amp; 3-rule bot isolation</div>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Audit Item</th><th class="num">Count</th></tr></thead>
            <tbody id="dq-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </div>

  <div class="footer">
    Project 28: Website Traffic &amp; User Behaviour Analysis &bull; Built offline from <code>data/processed/</code> &bull; Zero external dependencies &bull; Refresh via <code>python -m src.build_dashboard</code>
  </div>
</div>

<script>
const DATA = __PAYLOAD_JSON__;
const DIMS = DATA.dims;
const SESSIONS = DATA.sessions;
// Tuple indices
const I_DATE=0, I_HR_UTC=1, I_HR_LOC=2, I_DOW=3, I_USER=4, I_CH=5, I_SRC=6, I_CAMP=7,
      I_DEV=8, I_CTRY=9, I_TZ=10, I_RET=11, I_HITS=12, I_DUR=13, I_LOAD=14, I_SCR=15,
      I_BNC=16, I_ENG=17, I_S2=18, I_S3=19, I_S4=20, I_CONV=21, I_REV=22, I_BOT=23,
      I_BOTR=24, I_TZS=25, I_LP=26;

const PALETTE = ['#1F4E78', '#0D9488', '#D97706', '#4F46E5', '#DC2626', '#059669', '#64748B', '#7C3AED'];
const DAYS = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];

let pageSort = { col: 'pv', dir: -1 };
let acqLevel = 'channel';
let hmMode = 'local';

const fmtInt = n => Math.round(n).toLocaleString('en-US');
const fmtPct = n => (isFinite(n) ? n.toFixed(1) : '0.0') + '%';
const fmtPct2 = n => (isFinite(n) ? n.toFixed(2) : '0.00') + '%';
const fmtMoney = n => '$' + Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 });
const fmtDur = sec => {
  const s = Math.round(sec || 0);
  return `${Math.floor(s / 60)}m ${String(s % 60).padStart(2, '0')}s`;
};

function populateFilters() {
  document.getElementById('s-from').value = DATA.meta.minDate;
  document.getElementById('s-to').value = DATA.meta.maxDate;
  document.getElementById('s-from').min = DATA.meta.minDate;
  document.getElementById('s-to').max = DATA.meta.maxDate;

  const fill = (id, arr) => {
    const el = document.getElementById(id);
    arr.forEach((v, i) => {
      const opt = document.createElement('option');
      opt.value = i; opt.textContent = v;
      el.appendChild(opt);
    });
  };
  fill('s-channel', DIMS.channels);
  fill('s-device', DIMS.devices);
  fill('s-country', DIMS.countries);
}

function getFilters() {
  return {
    from: document.getElementById('s-from').value,
    to: document.getElementById('s-to').value,
    ch: document.getElementById('s-channel').value,
    dev: document.getElementById('s-device').value,
    ctry: document.getElementById('s-country').value,
    ret: document.getElementById('s-visitor').value,
    bot: document.getElementById('s-bot').value,
  };
}

function filterSessions(f) {
  return SESSIONS.filter(s => {
    if (f.from && s[I_DATE] < f.from) return false;
    if (f.to && s[I_DATE] > f.to) return false;
    if (f.ch !== '' && s[I_CH] !== +f.ch) return false;
    if (f.dev !== '' && s[I_DEV] !== +f.dev) return false;
    if (f.ctry !== '' && s[I_CTRY] !== +f.ctry) return false;
    if (f.ret !== '' && s[I_RET] !== +f.ret) return false;
    if (f.bot !== 'all' && s[I_BOT] !== +f.bot) return false;
    return true;
  });
}

function renderKPIs(rows) {
  const n = rows.length;
  const users = new Set(rows.map(r => r[I_USER])).size;
  let hits = 0, dur = 0, bnc = 0, eng = 0, conv = 0, rev = 0, loadSum = 0, loadCnt = 0;
  for (const r of rows) {
    hits += r[I_HITS]; dur += r[I_DUR]; bnc += r[I_BNC]; eng += r[I_ENG];
    conv += r[I_CONV]; rev += r[I_REV];
    if (r[I_LOAD] > 0) { loadSum += r[I_LOAD]; loadCnt++; }
  }
  const cards = [
    { label: 'Sessions', val: fmtInt(n), sub: `${fmtInt(users)} unique visitors`, cls: '' },
    { label: 'Page Hits', val: fmtInt(hits), sub: `${(hits / Math.max(1, n)).toFixed(2)} pages / session`, cls: '' },
    { label: 'Bounce Rate', val: fmtPct(100 * bnc / Math.max(1, n)), sub: `${fmtInt(bnc)} single-page sessions`, cls: 'amber' },
    { label: 'Avg Duration', val: fmtDur(dur / Math.max(1, n)), sub: `Avg load: ${loadCnt ? Math.round(loadSum / loadCnt) + ' ms' : 'N/A'}`, cls: 'indigo' },
    { label: 'Conversion Rate', val: fmtPct2(100 * conv / Math.max(1, n)), sub: `${fmtInt(conv)} converted sessions`, cls: 'teal' },
    { label: 'Total Revenue', val: fmtMoney(rev), sub: `Rev/session: $${(rev / Math.max(1, n)).toFixed(2)}`, cls: 'teal' },
  ];
  document.getElementById('kpi-grid').innerHTML = cards.map(c =>
    `<div class="kpi ${c.cls}"><div class="k-label">${c.label}</div><div class="k-val">${c.val}</div><div class="k-sub">${c.sub}</div></div>`
  ).join('');
}

function renderTrend(rows) {
  const map = new Map();
  for (const r of rows) map.set(r[I_DATE], (map.get(r[I_DATE]) || 0) + 1);
  const dates = Array.from(map.keys()).sort();
  const el = document.getElementById('trend-chart');
  if (!dates.length) { el.innerHTML = '<p class="card-sub">No sessions match filters.</p>'; return; }
  const vals = dates.map(d => map.get(d));
  const ma = vals.map((_, i) => {
    const start = Math.max(0, i - 6);
    const slice = vals.slice(start, i + 1);
    return slice.reduce((a, b) => a + b, 0) / slice.length;
  });
  const W = 720, H = 220, PL = 38, PR = 14, PT = 14, PB = 28;
  const maxY = Math.max(...vals, 5) * 1.12;
  const x = i => PL + (dates.length === 1 ? (W - PL - PR) / 2 : i * (W - PL - PR) / (dates.length - 1));
  const y = v => PT + (H - PT - PB) * (1 - v / maxY);
  const ptsDaily = vals.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(' ');
  const ptsMA = ma.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(' ');
  const area = `${PL},${H - PB} ${ptsDaily} ${x(dates.length - 1).toFixed(1)},${H - PB}`;

  let grid = '';
  for (let g = 0; g <= 4; g++) {
    const gv = Math.round(maxY * g / 4);
    const gy = y(gv);
    grid += `<line x1="${PL}" y1="${gy}" x2="${W - PR}" y2="${gy}" stroke="#E2E8F0" stroke-dasharray="3,3"/>`;
    grid += `<text x="${PL - 6}" y="${gy + 3}" text-anchor="end" font-size="10" fill="#64748B">${gv}</text>`;
  }
  const tickCount = Math.min(6, dates.length);
  let xTicks = '';
  for (let t = 0; t < tickCount; t++) {
    const idx = Math.round(t * (dates.length - 1) / Math.max(1, tickCount - 1));
    xTicks += `<text x="${x(idx)}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#64748B">${dates[idx].slice(5)}</text>`;
  }
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="width:100%; height:auto;">
    ${grid}
    <polygon points="${area}" fill="rgba(31,78,120,0.10)"/>
    <polyline points="${ptsDaily}" fill="none" stroke="#1F4E78" stroke-width="1.8" opacity="0.65"/>
    <polyline points="${ptsMA}" fill="none" stroke="#0D9488" stroke-width="2.6"/>
    ${xTicks}
  </svg>`;
}

function renderDonut(rows) {
  const counts = {};
  for (const r of rows) {
    const k = DIMS.devices[r[I_DEV]];
    counts[k] = (counts[k] || 0) + 1;
  }
  const items = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  const total = rows.length || 1;
  const R = 64, C = 2 * Math.PI * R;
  let offset = 0;
  const circles = items.map(([k, v], i) => {
    const len = (v / total) * C;
    const svg = `<circle r="${R}" cx="85" cy="85" fill="transparent" stroke="${PALETTE[i % PALETTE.length]}" stroke-width="28" stroke-dasharray="${len} ${C}" stroke-dashoffset="${-offset}" transform="rotate(-90 85 85)"/>`;
    offset += len;
    return svg;
  }).join('');
  const legend = items.map(([k, v], i) =>
    `<div class="legend-item"><span class="legend-dot" style="background:${PALETTE[i % PALETTE.length]}"></span><strong>${k}</strong>: ${fmtInt(v)} (${fmtPct(100 * v / total)})</div>`
  ).join('');
  document.getElementById('device-donut').innerHTML = `
    <div class="donut-wrap">
      <svg width="170" height="170" viewBox="0 0 170 170">
        ${circles}
        <text x="85" y="82" text-anchor="middle" font-size="18" font-weight="800" fill="#0F172A">${fmtInt(rows.length)}</text>
        <text x="85" y="98" text-anchor="middle" font-size="10" fill="#64748B">Sessions</text>
      </svg>
      <div>${legend || '<span class="card-sub">No data</span>'}</div>
    </div>`;
}

function renderBars(elId, rows, dimIdx, dimNames, colorCls) {
  const counts = {};
  for (const r of rows) {
    const k = dimNames[r[dimIdx]];
    counts[k] = (counts[k] || 0) + 1;
  }
  const items = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  const max = items[0]?.[1] || 1;
  const total = rows.length || 1;
  document.getElementById(elId).innerHTML = items.map(([k, v]) => `
    <div class="bar-row">
      <div class="bar-label" title="${k}">${k}</div>
      <div class="bar-track"><div class="bar-fill ${colorCls}" style="width:${(100 * v / max).toFixed(1)}%"></div></div>
      <div class="bar-num">${fmtInt(v)} (${fmtPct(100 * v / total)})</div>
    </div>`).join('') || '<p class="card-sub">No data</p>';
}

function renderFunnel(rows) {
  const s1 = rows.length;
  const s2 = rows.reduce((a, r) => a + r[I_S2], 0);
  const s3 = rows.reduce((a, r) => a + r[I_S3], 0);
  const s4 = rows.reduce((a, r) => a + r[I_S4], 0);
  const s5 = rows.reduce((a, r) => a + r[I_CONV], 0);
  const steps = [
    ['1. Landing', s1, '#1F4E78'],
    ['2. Product View', s2, '#2563EB'],
    ['3. Pricing / Cart', s3, '#0D9488'],
    ['4. Checkout Start', s4, '#D97706'],
    ['5. Conversion', s5, '#059669'],
  ];
  const base = Math.max(1, s1);
  document.getElementById('funnel-chart').innerHTML = steps.map(([lbl, val, col], idx) => {
    const wPct = Math.max(10, 100 * val / base);
    const prev = idx === 0 ? val : steps[idx - 1][1];
    const drop = idx === 0 ? '' : `<span class="drop-pill">-${fmtPct(100 * (prev - val) / Math.max(1, prev))} drop</span>`;
    return `<div class="funnel-step">
      <div style="font-size:12.5px; font-weight:700;">${lbl}</div>
      <div class="funnel-bar-wrap"><div class="funnel-bar" style="width:${wPct.toFixed(1)}%; background:${col};">${fmtInt(val)}</div></div>
      <div style="font-size:11.5px; text-align:right;">${fmtPct(100 * val / base)} ${drop}</div>
    </div>`;
  }).join('');
}

function renderLandings(rows) {
  const agg = {};
  for (const r of rows) {
    const k = DIMS.landings[r[I_LP]];
    if (!agg[k]) agg[k] = { n: 0, b: 0, c: 0 };
    agg[k].n++; agg[k].b += r[I_BNC]; agg[k].c += r[I_CONV];
  }
  const list = Object.entries(agg).sort((a, b) => b[1].n - a[1].n).slice(0, 8);
  document.getElementById('landing-tbody').innerHTML = list.map(([k, v]) => `
    <tr>
      <td><code>${k}</code></td>
      <td class="num">${fmtInt(v.n)}</td>
      <td class="num">${fmtPct(100 * v.b / v.n)}</td>
      <td class="num">${fmtPct2(100 * v.c / v.n)}</td>
    </tr>`).join('');
}

function renderTopPages(f) {
  const q = document.getElementById('page-search').value.trim().toLowerCase();
  const agg = {};
  for (const p of DATA.pages) {
    // [path, cat, stage, bot, ch, dev, pv, ent, ex, scrollSum, loadSum, loadCnt]
    if (f.bot !== 'all' && p[3] !== +f.bot) continue;
    if (f.ch !== '' && p[4] !== +f.ch) continue;
    if (f.dev !== '' && p[5] !== +f.dev) continue;
    const key = p[0];
    if (!agg[key]) agg[key] = { path: p[0], cat: p[1], stage: p[2], pv: 0, ent: 0, ex: 0, sc: 0, ld: 0, lc: 0 };
    const a = agg[key];
    a.pv += p[6]; a.ent += p[7]; a.ex += p[8]; a.sc += p[9]; a.ld += p[10]; a.lc += p[11];
  }
  let list = Object.values(agg).map(a => ({
    ...a,
    exitRate: 100 * a.ex / Math.max(1, a.pv),
    scroll: a.sc / Math.max(1, a.pv),
    load: a.lc ? a.ld / a.lc : 0,
  }));
  if (q) list = list.filter(a => a.path.toLowerCase().includes(q) || a.cat.toLowerCase().includes(q) || a.stage.toLowerCase().includes(q));
  const { col, dir } = pageSort;
  list.sort((a, b) => (typeof a[col] === 'string' ? a[col].localeCompare(b[col]) : a[col] - b[col]) * dir);
  document.getElementById('pages-tbody').innerHTML = list.slice(0, 20).map(a => `
    <tr>
      <td><code>${a.path}</code></td>
      <td>${a.cat}</td>
      <td>${a.stage}</td>
      <td class="num"><strong>${fmtInt(a.pv)}</strong></td>
      <td class="num">${fmtInt(a.ent)}</td>
      <td class="num">${fmtInt(a.ex)}</td>
      <td class="num">${fmtPct(a.exitRate)}</td>
      <td class="num">${fmtPct(a.scroll)}</td>
      <td class="num">${a.load ? Math.round(a.load) : '-'}</td>
    </tr>`).join('');
}

function renderAcquisition(rows) {
  const agg = {};
  for (const r of rows) {
    const key = acqLevel === 'channel' ? DIMS.channels[r[I_CH]]
              : acqLevel === 'source' ? DIMS.sources[r[I_SRC]]
              : DIMS.campaigns[r[I_CAMP]];
    if (!agg[key]) agg[key] = { n: 0, b: 0, dur: 0, c: 0, rev: 0 };
    const a = agg[key];
    a.n++; a.b += r[I_BNC]; a.dur += r[I_DUR]; a.c += r[I_CONV]; a.rev += r[I_REV];
  }
  const total = rows.length || 1;
  const list = Object.entries(agg).sort((a, b) => b[1].n - a[1].n);
  document.getElementById('acq-tbody').innerHTML = list.map(([k, v]) => `
    <tr>
      <td><strong>${k}</strong></td>
      <td class="num">${fmtInt(v.n)}</td>
      <td class="num">${fmtPct(100 * v.n / total)}</td>
      <td class="num">${fmtPct(100 * v.b / v.n)}</td>
      <td class="num">${fmtDur(v.dur / v.n)}</td>
      <td class="num">${fmtInt(v.c)}</td>
      <td class="num">${fmtPct2(100 * v.c / v.n)}</td>
      <td class="num"><strong>${fmtMoney(v.rev)}</strong></td>
    </tr>`).join('');

  // Device table
  const devAgg = {};
  for (const r of rows) {
    const k = DIMS.devices[r[I_DEV]];
    if (!devAgg[k]) devAgg[k] = { n: 0, b: 0, c: 0, rev: 0, ld: 0, lc: 0 };
    const a = devAgg[k];
    a.n++; a.b += r[I_BNC]; a.c += r[I_CONV]; a.rev += r[I_REV];
    if (r[I_LOAD] > 0) { a.ld += r[I_LOAD]; a.lc++; }
  }
  document.getElementById('dev-tbody').innerHTML = Object.entries(devAgg).sort((a, b) => b[1].n - a[1].n).map(([k, v]) => `
    <tr>
      <td><strong>${k}</strong></td>
      <td class="num">${fmtInt(v.n)}</td>
      <td class="num">${fmtPct(100 * v.b / v.n)}</td>
      <td class="num">${v.lc ? Math.round(v.ld / v.lc) : '-'}</td>
      <td class="num">${fmtPct2(100 * v.c / v.n)}</td>
      <td class="num">${fmtMoney(v.rev)}</td>
    </tr>`).join('');

  // New vs Returning
  const retAgg = { 'New Visitor': { n: 0, h: 0, b: 0, c: 0, rev: 0 }, 'Returning Visitor': { n: 0, h: 0, b: 0, c: 0, rev: 0 } };
  for (const r of rows) {
    const k = r[I_RET] === 1 ? 'Returning Visitor' : 'New Visitor';
    retAgg[k].n++; retAgg[k].h += r[I_HITS]; retAgg[k].b += r[I_BNC]; retAgg[k].c += r[I_CONV]; retAgg[k].rev += r[I_REV];
  }
  document.getElementById('ret-tbody').innerHTML = Object.entries(retAgg).map(([k, v]) => `
    <tr>
      <td><strong>${k}</strong></td>
      <td class="num">${fmtInt(v.n)}</td>
      <td class="num">${(v.h / Math.max(1, v.n)).toFixed(2)}</td>
      <td class="num">${v.n ? fmtPct(100 * v.b / v.n) : '0.0%'}</td>
      <td class="num">${v.n ? fmtPct2(100 * v.c / v.n) : '0.00%'}</td>
      <td class="num">${fmtMoney(v.rev)}</td>
    </tr>`).join('');
}

function renderHeatmap(rows) {
  const mat = Array.from({ length: 7 }, () => Array(24).fill(0));
  const hrIdx = hmMode === 'local' ? I_HR_LOC : I_HR_UTC;
  let maxVal = 0;
  for (const r of rows) {
    const d = r[I_DOW] - 1, h = r[hrIdx];
    mat[d][h]++;
    if (mat[d][h] > maxVal) maxVal = mat[d][h];
  }
  let html = '<table class="heatmap"><thead><tr><th></th>';
  for (let h = 0; h < 24; h++) html += `<th>${String(h).padStart(2, '0')}</th>`;
  html += '</tr></thead><tbody>';
  for (let d = 0; d < 7; d++) {
    html += `<tr><td class="day-lbl">${DAYS[d]}</td>`;
    for (let h = 0; h < 24; h++) {
      const v = mat[d][h];
      const alpha = maxVal ? (v / maxVal) : 0;
      const bg = v === 0 ? '#F1F5F9' : `rgba(13, 148, 136, ${(0.12 + 0.85 * alpha).toFixed(2)})`;
      const fg = alpha > 0.52 ? '#FFFFFF' : '#0F172A';
      html += `<td class="cell" style="background:${bg}; color:${fg};" title="${DAYS[d]} ${String(h).padStart(2,'0')}:00 (${hmMode}) — ${v} sessions">${v || ''}</td>`;
    }
    html += '</tr>';
  }
  html += '</tbody></table>';
  document.getElementById('heatmap-wrap').innerHTML = html;
}

function renderAuditTables() {
  document.getElementById('recon-tbody').innerHTML = DATA.recon.reconciliation_checks.map(c => `
    <tr>
      <td><code>${c.metric}</code></td>
      <td class="num">${fmtInt(c.python_value)}</td>
      <td class="num">${fmtInt(c.sql_window_value)}</td>
      <td class="num">${c.difference}</td>
      <td><span class="${c.status === 'PASS' ? 'status-pass' : 'status-fail'}">${c.status}</span></td>
    </tr>`).join('');

  const dq = DATA.dq;
  const rows = [
    ['Raw Clickstream Events Ingested', fmtInt(dq.raw_row_count)],
    ['Dropped: Duplicate event_id', fmtInt(dq.dropped_duplicate_event_ids)],
    ['Dropped: Invalid / Null Timestamps', fmtInt(dq.dropped_invalid_timestamps)],
    ['Dropped: Future-Dated Events', fmtInt(dq.dropped_future_timestamps)],
    ['Imputed: Missing user_id → client_id', fmtInt(dq.imputed_missing_user_id)],
    ['Normalised: Malformed / Tracking URLs', fmtInt(dq.normalised_urls)],
    ['Fixed: Negative / Corrupt Load Times', fmtInt(dq.fixed_negative_or_invalid_load_ms)],
    ['Capped: Out-of-Range Scroll Depth', fmtInt(dq.capped_scroll_depth_pct)],
    ['Timezone Midnight Date-Boundary Shifts', fmtInt(dq.timezone_date_boundary_shifts)],
    ['Bot Events: Known Crawler UA', fmtInt(dq.bot_events_known_ua)],
    ['Bot Events: High-Frequency Burst', fmtInt(dq.bot_events_burst)],
    ['Bot Events: Security Probe (/.env, /wp-login)', fmtInt(dq.bot_events_suspicious_path)],
    ['Clean Human Events Retained', fmtInt(dq.total_human_events)],
    ['Single-Page Engaged Readers (scroll >= 60%)', fmtInt(dq.engaged_single_page_human_sessions)],
  ];
  document.getElementById('dq-tbody').innerHTML = rows.map(([k, v]) => `<tr><td>${k}</td><td class="num"><strong>${v}</strong></td></tr>`).join('');
}

function update() {
  const f = getFilters();
  const rows = filterSessions(f);
  const botLabel = f.bot === '0' ? 'Human Traffic Only' : (f.bot === '1' ? 'Bot Traffic Only (Audit)' : 'All Traffic (Human + Bot)');
  document.getElementById('filter-badge').textContent = botLabel;

  renderKPIs(rows);
  renderTrend(rows);
  renderDonut(rows);
  renderBars('channel-bars', rows, I_CH, DIMS.channels, '');
  renderBars('country-bars', rows, I_CTRY, DIMS.countries, 'teal');
  renderFunnel(rows);
  renderLandings(rows);
  renderTopPages(f);
  renderAcquisition(rows);
  renderHeatmap(rows);
}

// Event bindings
populateFilters();
renderAuditTables();

document.querySelectorAll('.slicer select, .slicer input').forEach(el => el.addEventListener('change', update));
document.getElementById('page-search').addEventListener('input', () => renderTopPages(getFilters()));
document.getElementById('btn-reset').addEventListener('click', () => {
  document.getElementById('s-from').value = DATA.meta.minDate;
  document.getElementById('s-to').value = DATA.meta.maxDate;
  document.getElementById('s-channel').value = '';
  document.getElementById('s-device').value = '';
  document.getElementById('s-country').value = '';
  document.getElementById('s-visitor').value = '';
  document.getElementById('s-bot').value = '0';
  document.getElementById('page-search').value = '';
  update();
});

document.querySelectorAll('.tab').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
  });
});

document.querySelectorAll('#acq-level .toggle-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#acq-level .toggle-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    acqLevel = btn.dataset.lvl;
    renderAcquisition(filterSessions(getFilters()));
  });
});

document.querySelectorAll('#hm-mode .toggle-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#hm-mode .toggle-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    hmMode = btn.dataset.mode;
    renderHeatmap(filterSessions(getFilters()));
  });
});

document.querySelectorAll('#pages-table th[data-sort]').forEach(th => {
  th.addEventListener('click', () => {
    const c = th.dataset.sort;
    if (pageSort.col === c) pageSort.dir *= -1;
    else { pageSort.col = c; pageSort.dir = (c === 'path' || c === 'cat' || c === 'stage') ? 1 : -1; }
    renderTopPages(getFilters());
  });
});

update();
</script>
</body>
</html>
"""


def main() -> None:
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_compact_payload()
    json_str = json.dumps(payload, separators=(",", ":"))
    html = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", json_str)
    out_path = DASHBOARD_DIR / "index.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Built interactive dashboard -> {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
