"""Production Python ETL, Cleaning, Bot Detection, Timezone Normalisation & Sessionisation Pipeline.

Zero external dependencies (pure Python 3.10+ stdlib) so it executes anywhere cleanly.
Outputs:
  - data/processed/clean_web_events.csv
  - data/processed/fact_sessions.csv
  - data/processed/dim_*.csv (date, time, page, traffic_source, device, user)
  - data/powerbi/*.csv (Power BI import-ready star schema copies)
  - reports/data_quality_metrics.json
"""

from __future__ import annotations

import csv
import json
import shutil
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from src.config import (
    BOT_BURST_MIN_EVENTS,
    BOT_BURST_WINDOW_SECONDS,
    CANONICAL_HOST,
    CHANNEL_MAP,
    CLEAN_EVENTS_FILE,
    COUNTRY_TZ_CONFIG,
    DATA_CUTOFF_UTC,
    ENGAGED_SESSION_MIN_SECONDS,
    FACT_SESSIONS_FILE,
    KNOWN_BOT_UA_REGEX,
    PAGE_CATALOGUE,
    POWERBI_DATA_DIR,
    PROCESSED_DIR,
    RAW_EVENTS_FILE,
    REPORTS_DIR,
    SESSION_TIMEOUT_SECONDS,
    SUSPICIOUS_PATHS,
    TRACKING_QUERY_PARAMS,
)

COUNTRY_NAME_MAP = {cc: name for cc, name, *_ in COUNTRY_TZ_CONFIG}


def parse_timestamp_to_utc(ts_str: str) -> tuple[datetime | None, datetime | None, str]:
    """Parse an ISO-8601 timestamp with offset into (dt_utc, dt_local_aware, offset_label)."""
    if not ts_str or not ts_str.strip():
        return None, None, ""
    raw = ts_str.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        offset = dt.utcoffset() or timedelta(0)
        total_min = int(offset.total_seconds() // 60)
        sign = "+" if total_min >= 0 else "-"
        hh, mm = divmod(abs(total_min), 60)
        offset_label = f"{sign}{hh:02d}:{mm:02d}"
        return dt.astimezone(timezone.utc), dt, offset_label
    except ValueError:
        return None, None, ""


def normalise_url(raw_url: str) -> tuple[str, str, dict[str, str]]:
    """Return (canonical_path, canonical_url, extracted_utm_params)."""
    if not raw_url or not raw_url.strip():
        return "/", f"https://{CANONICAL_HOST}/", {}
    parsed = urlparse(raw_url.strip())
    path = (parsed.path or "/").lower().strip()
    if not path.startswith("/"):
        path = "/" + path
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")

    qs = parse_qs(parsed.query)
    utm_from_url: dict[str, str] = {}
    kept_params = []
    for key, vals in sorted(qs.items()):
        lk = key.lower()
        if lk in ("utm_source", "utm_medium", "utm_campaign") and vals:
            utm_from_url[lk] = vals[0].strip().lower()
        if lk not in TRACKING_QUERY_PARAMS and vals:
            kept_params.append(f"{lk}={vals[0]}")

    canonical_url = f"https://{CANONICAL_HOST}{path}"
    if kept_params:
        canonical_url += "?" + "&".join(kept_params)
    return path, canonical_url, utm_from_url


def normalise_referrer_domain(referrer_url: str) -> str:
    if not referrer_url or not referrer_url.strip():
        return "(direct)"
    try:
        host = urlparse(referrer_url.strip()).netloc.lower()
        return host.removeprefix("www.") or "(direct)"
    except ValueError:
        return "(direct)"


def classify_channel(medium: str) -> str:
    return CHANNEL_MAP.get(medium.strip().lower(), "Referral")


def detect_bot_burst_events(events_by_client: dict[str, list[dict[str, Any]]]) -> set[str]:
    """Flag client_ids exhibiting >= BOT_BURST_MIN_EVENTS within BOT_BURST_WINDOW_SECONDS."""
    burst_clients: set[str] = set()
    for cid, evs in events_by_client.items():
        if len(evs) < BOT_BURST_MIN_EVENTS:
            continue
        ts_list = sorted(ev["_dt_utc"] for ev in evs)
        left = 0
        for right in range(len(ts_list)):
            while (ts_list[right] - ts_list[left]).total_seconds() > BOT_BURST_WINDOW_SECONDS:
                left += 1
            if right - left + 1 >= BOT_BURST_MIN_EVENTS:
                burst_clients.add(cid)
                break
    return burst_clients


def run_pipeline(raw_path: Path = RAW_EVENTS_FILE) -> dict[str, Any]:
    """Execute full cleaning, bot detection, timezone normalisation, sessionisation & star-schema export."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    POWERBI_DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    cutoff_dt = datetime.fromisoformat(DATA_CUTOFF_UTC)

    dq: dict[str, Any] = {
        "raw_row_count": 0,
        "dropped_duplicate_event_ids": 0,
        "dropped_invalid_timestamps": 0,
        "dropped_future_timestamps": 0,
        "imputed_missing_user_id": 0,
        "fixed_negative_or_invalid_load_ms": 0,
        "fixed_null_load_ms": 0,
        "capped_extreme_load_ms": 0,
        "capped_scroll_depth_pct": 0,
        "normalised_urls": 0,
        "normalised_utm_casing": 0,
        "timezone_date_boundary_shifts": 0,
        "bot_events_known_ua": 0,
        "bot_events_burst": 0,
        "bot_events_suspicious_path": 0,
        "total_bot_events": 0,
        "total_human_events": 0,
        "clean_event_count": 0,
    }

    seen_event_ids: set[str] = set()
    cleaned_events: list[dict[str, Any]] = []

    with raw_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for raw in reader:
            dq["raw_row_count"] += 1
            eid = (raw.get("event_id") or "").strip()
            if eid in seen_event_ids:
                dq["dropped_duplicate_event_ids"] += 1
                continue
            seen_event_ids.add(eid)

            dt_utc, dt_local, offset_label = parse_timestamp_to_utc(raw.get("event_timestamp_local", ""))
            if dt_utc is None or dt_local is None:
                dq["dropped_invalid_timestamps"] += 1
                continue

            if dt_utc > cutoff_dt:
                dq["dropped_future_timestamps"] += 1
                continue

            # Visitor identity: use user_id when present, fall back to client_id
            raw_uid = (raw.get("user_id") or "").strip()
            cid = (raw.get("client_id") or "").strip() or f"ANON-{eid}"
            if not raw_uid:
                dq["imputed_missing_user_id"] += 1
                visitor_key = f"ANON::{cid}"
                is_identified = 0
            else:
                visitor_key = raw_uid
                is_identified = 1

            # URL canonicalisation
            raw_url = (raw.get("page_url") or "").strip()
            page_path, canonical_url, utm_from_url = normalise_url(raw_url)
            if raw_url != canonical_url:
                dq["normalised_urls"] += 1

            # UTM normalisation
            raw_src = (raw.get("utm_source") or "").strip()
            raw_med = (raw.get("utm_medium") or "").strip()
            raw_camp = (raw.get("utm_campaign") or "").strip()
            if raw_src != raw_src.lower() or raw_med != raw_med.lower() or raw_camp != raw_camp.strip():
                dq["normalised_utm_casing"] += 1

            utm_source = (raw_src or utm_from_url.get("utm_source") or "direct").lower()
            utm_medium = (raw_med or utm_from_url.get("utm_medium") or "(none)").lower()
            utm_campaign = (raw_camp or utm_from_url.get("utm_campaign") or "(not set)").lower().strip()
            if utm_source == "direct" and utm_medium == "(none)":
                utm_campaign = "(direct)"
            channel = classify_channel(utm_medium)

            # Page load time cleaning
            raw_load = (raw.get("page_load_ms") or "").strip()
            load_ms: int | None
            if raw_load == "":
                load_ms = None
                dq["fixed_null_load_ms"] += 1
            else:
                try:
                    val = int(float(raw_load))
                    if val <= 0:
                        load_ms = None
                        dq["fixed_negative_or_invalid_load_ms"] += 1
                    elif val > 15000:
                        load_ms = 15000
                        dq["capped_extreme_load_ms"] += 1
                    else:
                        load_ms = val
                except ValueError:
                    load_ms = None
                    dq["fixed_negative_or_invalid_load_ms"] += 1

            # Scroll depth bounds [0, 100]
            try:
                scroll_pct = int(float((raw.get("scroll_depth_pct") or "0").strip()))
            except ValueError:
                scroll_pct = 0
            if scroll_pct < 0 or scroll_pct > 100:
                scroll_pct = max(0, min(100, scroll_pct))
                dq["capped_scroll_depth_pct"] += 1

            # Revenue
            try:
                revenue_usd = round(max(0.0, float((raw.get("revenue_usd") or "0").strip())), 2)
            except ValueError:
                revenue_usd = 0.0

            # Timezone boundary shift check
            utc_date_str = dt_utc.strftime("%Y-%m-%d")
            local_date_str = dt_local.strftime("%Y-%m-%d")
            date_shifted = 1 if utc_date_str != local_date_str else 0
            if date_shifted:
                dq["timezone_date_boundary_shifts"] += 1

            # Page metadata lookup
            page_meta = PAGE_CATALOGUE.get(page_path, ("Other Page", "Other", 0, "Non-Funnel"))
            page_title, page_category, funnel_stage_num, funnel_stage_name = page_meta

            ua = (raw.get("user_agent") or "").strip()
            country_code = (raw.get("country_code") or "ZZ").strip().upper()
            tz_name = (raw.get("visitor_timezone") or "UTC").strip()

            cleaned_events.append({
                "event_id": eid,
                "_dt_utc": dt_utc,
                "event_timestamp_utc": dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "event_timestamp_local": dt_local.isoformat(timespec="seconds"),
                "event_date_utc": utc_date_str,
                "event_date_local": local_date_str,
                "event_hour_utc": dt_utc.hour,
                "event_hour_local": dt_local.hour,
                "day_of_week_utc": dt_utc.strftime("%A"),
                "day_of_week_num_utc": dt_utc.weekday() + 1,  # 1=Mon..7=Sun
                "visitor_timezone": tz_name,
                "utc_offset": offset_label,
                "tz_date_shifted": date_shifted,
                "visitor_key": visitor_key,
                "user_id": raw_uid if raw_uid else "",
                "client_id": cid,
                "is_identified_user": is_identified,
                "event_type": (raw.get("event_type") or "page_view").strip().lower(),
                "page_path": page_path,
                "canonical_url": canonical_url,
                "page_title": page_title,
                "page_category": page_category,
                "funnel_stage_num": funnel_stage_num,
                "funnel_stage_name": funnel_stage_name,
                "referrer_domain": normalise_referrer_domain(raw.get("referrer_url", "")),
                "channel": channel,
                "utm_source": utm_source,
                "utm_medium": utm_medium,
                "utm_campaign": utm_campaign,
                "device_category": (raw.get("device_category") or "Unknown").strip(),
                "os_name": (raw.get("os_name") or "Unknown").strip(),
                "browser_name": (raw.get("browser_name") or "Unknown").strip(),
                "user_agent": ua,
                "country_code": country_code,
                "country_name": COUNTRY_NAME_MAP.get(country_code, "Other"),
                "ip_address": (raw.get("ip_address") or "").strip(),
                "page_load_ms": "" if load_ms is None else load_ms,
                "scroll_depth_pct": scroll_pct,
                "revenue_usd": f"{revenue_usd:.2f}",
                "order_id": (raw.get("order_id") or "").strip(),
                "is_bot": 0,
                "bot_reason": "human",
            })

    # Bot detection pass 1 (group by client_id for burst detection)
    events_by_client: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ev in cleaned_events:
        events_by_client[ev["client_id"]].append(ev)

    burst_clients = detect_bot_burst_events(events_by_client)
    suspicious_clients = {ev["client_id"] for ev in cleaned_events if ev["page_path"] in SUSPICIOUS_PATHS}

    for ev in cleaned_events:
        if KNOWN_BOT_UA_REGEX.search(ev["user_agent"]):
            ev["is_bot"] = 1
            ev["bot_reason"] = "known_bot_ua"
            dq["bot_events_known_ua"] += 1
        elif ev["client_id"] in suspicious_clients:
            ev["is_bot"] = 1
            ev["bot_reason"] = "suspicious_path"
            dq["bot_events_suspicious_path"] += 1
        elif ev["client_id"] in burst_clients:
            ev["is_bot"] = 1
            ev["bot_reason"] = "high_frequency_burst"
            dq["bot_events_burst"] += 1
        else:
            ev["is_bot"] = 0
            ev["bot_reason"] = "human"

    dq["total_bot_events"] = dq["bot_events_known_ua"] + dq["bot_events_suspicious_path"] + dq["bot_events_burst"]
    dq["clean_event_count"] = len(cleaned_events)
    dq["total_human_events"] = dq["clean_event_count"] - dq["total_bot_events"]

    # Sort events deterministically for sessionisation: (visitor_key, _dt_utc, event_id)
    cleaned_events.sort(key=lambda e: (e["visitor_key"], e["_dt_utc"], e["event_id"]))

    # Dimension builders
    dim_page_map: dict[str, int] = {}
    dim_pages: list[dict[str, Any]] = []
    for ev in cleaned_events:
        p = ev["page_path"]
        if p not in dim_page_map:
            pid = len(dim_pages) + 1
            dim_page_map[p] = pid
            dim_pages.append({
                "page_key": pid,
                "page_path": p,
                "page_title": ev["page_title"],
                "page_category": ev["page_category"],
                "funnel_stage_num": ev["funnel_stage_num"],
                "funnel_stage_name": ev["funnel_stage_name"],
            })

    dim_src_map: dict[tuple[str, str, str, str], int] = {}
    dim_sources: list[dict[str, Any]] = []
    for ev in cleaned_events:
        sk = (ev["channel"], ev["utm_source"], ev["utm_medium"], ev["utm_campaign"])
        if sk not in dim_src_map:
            sid = len(dim_sources) + 1
            dim_src_map[sk] = sid
            dim_sources.append({
                "source_key": sid,
                "channel": sk[0],
                "utm_source": sk[1],
                "utm_medium": sk[2],
                "utm_campaign": sk[3],
            })

    dim_dev_map: dict[tuple[str, str, str], int] = {}
    dim_devices: list[dict[str, Any]] = []
    for ev in cleaned_events:
        dk = (ev["device_category"], ev["os_name"], ev["browser_name"])
        if dk not in dim_dev_map:
            did = len(dim_devices) + 1
            dim_dev_map[dk] = did
            dim_devices.append({
                "device_key": did,
                "device_category": dk[0],
                "os_name": dk[1],
                "browser_name": dk[2],
            })

    # Sessionisation (30-minute inactivity timeout per visitor_key)
    events_by_visitor: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ev in cleaned_events:
        events_by_visitor[ev["visitor_key"]].append(ev)

    fact_sessions: list[dict[str, Any]] = []
    dim_users: list[dict[str, Any]] = []
    session_seq = 1
    user_seq = 1
    user_key_map: dict[str, int] = {}

    for vkey in sorted(events_by_visitor.keys()):
        evs = events_by_visitor[vkey]
        user_key = user_seq
        user_seq += 1
        user_key_map[vkey] = user_key

        first_ev_all = evs[0]
        last_ev_all = evs[-1]

        # Partition visitor events into sessions where inactivity gap > SESSION_TIMEOUT_SECONDS
        visitor_sessions: list[list[dict[str, Any]]] = []
        current_sess: list[dict[str, Any]] = []
        prev_dt: datetime | None = None

        for ev in evs:
            cur_dt = ev["_dt_utc"]
            if prev_dt is None:
                gap_sec = 0
                is_new = True
            else:
                gap_sec = int((cur_dt - prev_dt).total_seconds())
                is_new = gap_sec > SESSION_TIMEOUT_SECONDS

            if is_new:
                if current_sess:
                    visitor_sessions.append(current_sess)
                current_sess = []

            ev["time_since_prev_event_sec"] = gap_sec if not is_new else 0
            ev["is_new_session"] = 1 if is_new else 0
            current_sess.append(ev)
            prev_dt = cur_dt

        if current_sess:
            visitor_sessions.append(current_sess)

        total_user_sessions = len(visitor_sessions)
        total_user_rev = sum(float(e["revenue_usd"]) for e in evs)

        dim_users.append({
            "user_key": user_key,
            "visitor_key": vkey,
            "user_id": first_ev_all["user_id"],
            "client_id": first_ev_all["client_id"],
            "is_identified_user": first_ev_all["is_identified_user"],
            "is_bot": 1 if all(e["is_bot"] == 1 for e in evs) else (1 if any(e["is_bot"] == 1 for e in evs) else 0),
            "first_seen_date_utc": first_ev_all["event_date_utc"],
            "last_seen_date_utc": last_ev_all["event_date_utc"],
            "primary_country_code": first_ev_all["country_code"],
            "primary_timezone": first_ev_all["visitor_timezone"],
            "total_sessions": total_user_sessions,
            "total_events": len(evs),
            "lifetime_revenue_usd": f"{total_user_rev:.2f}",
        })

        for sess_num, s_events in enumerate(visitor_sessions, start=1):
            session_id = f"SES-{session_seq:07d}"
            session_seq += 1

            first_ev = s_events[0]
            last_ev = s_events[-1]

            for pos, ev in enumerate(s_events, start=1):
                ev["session_id"] = session_id
                ev["session_number_for_user"] = sess_num
                ev["event_seq_in_session"] = pos
                ev["user_key"] = user_key
                ev["page_key"] = dim_page_map[ev["page_path"]]
                ev["source_key"] = dim_src_map[(ev["channel"], ev["utm_source"], ev["utm_medium"], ev["utm_campaign"])]
                ev["device_key"] = dim_dev_map[(ev["device_category"], ev["os_name"], ev["browser_name"])]
                ev["date_key_utc"] = int(ev["event_date_utc"].replace("-", ""))
                ev["date_key_local"] = int(ev["event_date_local"].replace("-", ""))
                ev["is_entrance"] = 1 if pos == 1 else 0
                ev["is_exit"] = 1 if pos == len(s_events) else 0

            event_count = len(s_events)
            pageviews = sum(1 for e in s_events if e["event_type"] == "page_view")
            # Every event is at least a page hit in our clickstream; pageviews count includes funnel interactions
            total_page_hits = event_count
            duration_sec = int((last_ev["_dt_utc"] - first_ev["_dt_utc"]).total_seconds())

            # Classic single-page bounce: exactly 1 page hit in the session
            is_bounce = 1 if total_page_hits == 1 else 0

            # Funnel stages reached inside this session
            reached_stages = {e["funnel_stage_num"] for e in s_events if e["funnel_stage_num"] > 0}
            reached_landing = 1 if (1 in reached_stages or first_ev["funnel_stage_num"] == 1) else 0
            reached_product = 1 if 2 in reached_stages else 0
            reached_pricing_cart = 1 if 3 in reached_stages else 0
            reached_checkout = 1 if 4 in reached_stages else 0
            reached_conversion = 1 if (5 in reached_stages or any(e["event_type"] in ("purchase", "generate_lead") for e in s_events)) else 0
            max_stage = max(reached_stages) if reached_stages else 0

            # Companion GA4-style engaged single-page flag (scroll >= 60% OR duration >= 10s OR converted)
            max_scroll = max(int(e["scroll_depth_pct"]) for e in s_events)
            is_engaged_session = 1 if (total_page_hits >= 2 or duration_sec >= ENGAGED_SESSION_MIN_SECONDS or reached_conversion == 1 or max_scroll >= 60) else 0

            is_bot_session = 1 if any(e["is_bot"] == 1 for e in s_events) else 0
            bot_reason = next((e["bot_reason"] for e in s_events if e["is_bot"] == 1), "human")

            session_revenue = round(sum(float(e["revenue_usd"]) for e in s_events), 2)
            load_vals = [int(e["page_load_ms"]) for e in s_events if e["page_load_ms"] != ""]
            avg_load_ms = round(sum(load_vals) / len(load_vals), 1) if load_vals else ""

            fact_sessions.append({
                "session_id": session_id,
                "user_key": user_key,
                "visitor_key": vkey,
                "user_id": first_ev["user_id"],
                "client_id": first_ev["client_id"],
                "session_number_for_user": sess_num,
                "is_returning_visitor": 1 if sess_num > 1 else 0,
                "session_start_utc": first_ev["event_timestamp_utc"],
                "session_end_utc": last_ev["event_timestamp_utc"],
                "session_start_local": first_ev["event_timestamp_local"],
                "date_key_utc": int(first_ev["event_date_utc"].replace("-", "")),
                "session_date_utc": first_ev["event_date_utc"],
                "session_date_local": first_ev["event_date_local"],
                "session_hour_utc": first_ev["event_hour_utc"],
                "session_hour_local": first_ev["event_hour_local"],
                "day_of_week_utc": first_ev["day_of_week_utc"],
                "day_of_week_num_utc": first_ev["day_of_week_num_utc"],
                "visitor_timezone": first_ev["visitor_timezone"],
                "utc_offset": first_ev["utc_offset"],
                "tz_date_shifted": 1 if any(e["tz_date_shifted"] == 1 for e in s_events) else 0,
                "country_code": first_ev["country_code"],
                "country_name": first_ev["country_name"],
                "source_key": first_ev["source_key"],
                "channel": first_ev["channel"],
                "utm_source": first_ev["utm_source"],
                "utm_medium": first_ev["utm_medium"],
                "utm_campaign": first_ev["utm_campaign"],
                "referrer_domain": first_ev["referrer_domain"],
                "device_key": first_ev["device_key"],
                "device_category": first_ev["device_category"],
                "os_name": first_ev["os_name"],
                "browser_name": first_ev["browser_name"],
                "landing_page_key": first_ev["page_key"],
                "landing_page_path": first_ev["page_path"],
                "exit_page_key": last_ev["page_key"],
                "exit_page_path": last_ev["page_path"],
                "event_count": event_count,
                "page_view_count": pageviews,
                "session_duration_sec": duration_sec,
                "avg_page_load_ms": avg_load_ms,
                "max_scroll_depth_pct": max_scroll,
                "is_bounce": is_bounce,
                "is_engaged_session": is_engaged_session,
                "reached_landing": reached_landing,
                "reached_product": reached_product,
                "reached_pricing_cart": reached_pricing_cart,
                "reached_checkout": reached_checkout,
                "is_converted": reached_conversion,
                "max_funnel_stage": max_stage,
                "revenue_usd": f"{session_revenue:.2f}",
                "is_bot": is_bot_session,
                "bot_reason": bot_reason,
            })

    # Build dim_date covering all observed UTC and local dates
    all_dates = sorted({e["event_date_utc"] for e in cleaned_events} | {e["event_date_local"] for e in cleaned_events})
    dim_dates = []
    for ds in all_dates:
        d = datetime.strptime(ds, "%Y-%m-%d").date()
        dim_dates.append({
            "date_key": int(ds.replace("-", "")),
            "full_date": ds,
            "year": d.year,
            "quarter": f"Q{(d.month - 1) // 3 + 1}",
            "month_num": d.month,
            "month_name": d.strftime("%B"),
            "year_month": d.strftime("%Y-%m"),
            "week_of_year": int(d.strftime("%W")),
            "day_of_month": d.day,
            "day_of_week_num": d.weekday() + 1,
            "day_of_week_name": d.strftime("%A"),
            "is_weekend": 1 if d.weekday() >= 5 else 0,
        })

    # Build dim_time (24 hourly buckets)
    dim_times = []
    for h in range(24):
        if 5 <= h < 12:
            period = "Morning"
        elif 12 <= h < 17:
            period = "Afternoon"
        elif 17 <= h < 21:
            period = "Evening"
        else:
            period = "Night"
        dim_times.append({
            "hour_key": h,
            "hour_24": f"{h:02d}:00",
            "hour_12_label": datetime(2026, 1, 1, h).strftime("%I %p").lstrip("0"),
            "day_period": period,
        })

    # Sort sessions chronologically
    fact_sessions.sort(key=lambda s: (s["session_start_utc"], s["session_id"]))

    # Compute summary stats for DQ report
    human_sessions = [s for s in fact_sessions if s["is_bot"] == 0]
    bot_sessions = [s for s in fact_sessions if s["is_bot"] == 1]
    dq["total_sessions"] = len(fact_sessions)
    dq["human_sessions"] = len(human_sessions)
    dq["bot_sessions"] = len(bot_sessions)
    dq["human_bounce_sessions"] = sum(s["is_bounce"] for s in human_sessions)
    dq["human_bounce_rate_pct"] = round(100 * dq["human_bounce_sessions"] / max(1, len(human_sessions)), 2)
    dq["human_converted_sessions"] = sum(s["is_converted"] for s in human_sessions)
    dq["human_conversion_rate_pct"] = round(100 * dq["human_converted_sessions"] / max(1, len(human_sessions)), 2)
    dq["human_total_revenue_usd"] = round(sum(float(s["revenue_usd"]) for s in human_sessions), 2)
    dq["bot_share_events_pct"] = round(100 * dq["total_bot_events"] / max(1, dq["clean_event_count"]), 2)
    dq["bot_share_sessions_pct"] = round(100 * len(bot_sessions) / max(1, len(fact_sessions)), 2)
    dq["bot_sessions_by_reason"] = dict(Counter(s["bot_reason"] for s in bot_sessions))
    dq["sessions_by_timezone"] = dict(Counter(s["visitor_timezone"] for s in human_sessions).most_common())
    dq["single_page_human_sessions"] = sum(1 for s in human_sessions if s["event_count"] == 1)
    dq["engaged_single_page_human_sessions"] = sum(1 for s in human_sessions if s["event_count"] == 1 and s["is_engaged_session"] == 1)
    dq["total_users_human"] = len({s["visitor_key"] for s in human_sessions})
    dq["date_range_utc"] = [all_dates[0], all_dates[-1]] if all_dates else []

    # Export clean_web_events.csv (drop internal _dt_utc helper)
    clean_cols = [
        "event_id", "session_id", "user_key", "visitor_key", "user_id", "client_id",
        "is_identified_user", "session_number_for_user", "event_seq_in_session",
        "is_new_session", "time_since_prev_event_sec", "event_timestamp_utc",
        "event_timestamp_local", "date_key_utc", "date_key_local", "event_date_utc",
        "event_date_local", "event_hour_utc", "event_hour_local", "day_of_week_utc",
        "day_of_week_num_utc", "visitor_timezone", "utc_offset", "tz_date_shifted",
        "event_type", "page_key", "page_path", "canonical_url", "page_category",
        "funnel_stage_num", "funnel_stage_name", "is_entrance", "is_exit",
        "source_key", "channel", "utm_source", "utm_medium", "utm_campaign",
        "referrer_domain", "device_key", "device_category", "os_name", "browser_name",
        "country_code", "country_name", "ip_address", "page_load_ms",
        "scroll_depth_pct", "revenue_usd", "order_id", "is_bot", "bot_reason",
    ]

    _write_csv(CLEAN_EVENTS_FILE, clean_cols, cleaned_events)
    _write_csv(FACT_SESSIONS_FILE, list(fact_sessions[0].keys()), fact_sessions)
    _write_csv(PROCESSED_DIR / "dim_date.csv", list(dim_dates[0].keys()), dim_dates)
    _write_csv(PROCESSED_DIR / "dim_time.csv", list(dim_times[0].keys()), dim_times)
    _write_csv(PROCESSED_DIR / "dim_page.csv", list(dim_pages[0].keys()), dim_pages)
    _write_csv(PROCESSED_DIR / "dim_traffic_source.csv", list(dim_sources[0].keys()), dim_sources)
    _write_csv(PROCESSED_DIR / "dim_device.csv", list(dim_devices[0].keys()), dim_devices)
    _write_csv(PROCESSED_DIR / "dim_user.csv", list(dim_users[0].keys()), dim_users)

    # Mirror clean star-schema CSVs to data/powerbi/ for one-click Power BI import
    for name in [
        "fact_sessions.csv",
        "clean_web_events.csv",
        "dim_date.csv",
        "dim_time.csv",
        "dim_page.csv",
        "dim_traffic_source.csv",
        "dim_device.csv",
        "dim_user.csv",
    ]:
        shutil.copy2(PROCESSED_DIR / name, POWERBI_DATA_DIR / name)

    # Save DQ metrics JSON
    dq_file = REPORTS_DIR / "data_quality_metrics.json"
    with dq_file.open("w", encoding="utf-8") as f:
        json.dump(dq, f, indent=2)

    return dq


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    dq = run_pipeline()
    print("Pipeline completed successfully.")
    print(f"  Raw rows             : {dq['raw_row_count']:,}")
    print(f"  Clean events         : {dq['clean_event_count']:,} (Human: {dq['total_human_events']:,} | Bot: {dq['total_bot_events']:,})")
    print(f"  Total sessions       : {dq['total_sessions']:,} (Human: {dq['human_sessions']:,} | Bot: {dq['bot_sessions']:,})")
    print(f"  Human bounce rate    : {dq['human_bounce_rate_pct']}%")
    print(f"  Human conversion rate: {dq['human_conversion_rate_pct']}% (${dq['human_total_revenue_usd']:,.2f})")


if __name__ == "__main__":
    main()
