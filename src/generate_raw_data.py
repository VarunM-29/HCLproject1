"""Generate a deterministic, realistic raw web analytics clickstream dataset.

Injects all key test cases required by Project 28:
- Bot traffic (known crawler UAs, high-frequency bursts, honeypot/probe paths)
- Single-page sessions (quick exits AND engaged single-page blog reads)
- Timezone differences (9 IANA/offset zones including midnight & date-boundary crossings)
- Dirty data (duplicate event_ids, missing user_ids, malformed URLs, negative/corrupt load times,
  future-dated events, out-of-order timestamps, trailing slashes, uppercase URLs, tracking params)
- Deterministic named fixture users for exact unit tests and manual hand verification
"""

from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta, timezone
from typing import Any

from src.config import (
    ANALYSIS_END_DATE,
    ANALYSIS_START_DATE,
    COUNTRY_TZ_CONFIG,
    RAW_CSV_COLUMNS,
    RAW_DIR,
    RAW_EVENTS_FILE,
    TRAFFIC_SOURCES,
)

SEED = 20260928

USER_AGENTS = {
    ("Desktop", "Windows", "Chrome"): "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36",
    ("Desktop", "Windows", "Edge"): "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36 Edg/128.0.0.0",
    ("Desktop", "macOS", "Safari"): "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6) AppleWebKit/605.1.15 Version/17.6 Safari/605.1.15",
    ("Desktop", "macOS", "Chrome"): "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36",
    ("Desktop", "Linux", "Firefox"): "Mozilla/5.0 (X11; Linux x86_64; rv:129.0) Gecko/20100101 Firefox/129.0",
    ("Mobile", "iOS", "Mobile Safari"): "Mozilla/5.0 (iPhone; CPU iPhone OS 17_6 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1",
    ("Mobile", "Android", "Chrome Mobile"): "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/128.0.0.0 Mobile Safari/537.36",
    ("Tablet", "iPadOS", "iPad Safari"): "Mozilla/5.0 (iPad; CPU OS 17_6 like Mac OS X) AppleWebKit/605.1.15 Version/17.6 Mobile/15E148 Safari/604.1",
    ("Tablet", "Android", "Chrome Tablet"): "Mozilla/5.0 (Linux; Android 13; SM-X710) AppleWebKit/537.36 Chrome/127.0.0.0 Safari/537.36",
}

DEVICE_WEIGHTS = [
    (("Desktop", "Windows", "Chrome"), 0.25),
    (("Desktop", "Windows", "Edge"), 0.11),
    (("Desktop", "macOS", "Safari"), 0.08),
    (("Desktop", "macOS", "Chrome"), 0.09),
    (("Desktop", "Linux", "Firefox"), 0.03),
    (("Mobile", "iOS", "Mobile Safari"), 0.19),
    (("Mobile", "Android", "Chrome Mobile"), 0.18),
    (("Tablet", "iPadOS", "iPad Safari"), 0.04),
    (("Tablet", "Android", "Chrome Tablet"), 0.03),
]

BOT_PROFILES = [
    ("Googlebot", "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)", "66.249.66.12"),
    ("Bingbot", "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)", "40.77.167.44"),
    ("AhrefsBot", "Mozilla/5.0 (compatible; AhrefsBot/7.0; +http://ahrefs.com/robot/)", "54.36.148.20"),
    ("SemrushBot", "Mozilla/5.0 (compatible; SemrushBot/7~bl; +http://www.semrush.com/bot.html)", "185.191.171.9"),
    ("HeadlessChrome", "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 HeadlessChrome/127.0.0.0 Safari/537.36", "34.122.88.15"),
    ("python-requests", "python-requests/2.32.3", "18.215.44.91"),
    ("curl", "curl/8.7.1", "52.91.19.203"),
]

LANDING_PAGES = [
    ("/", 0.30),
    ("/landing/summer-promo", 0.14),
    ("/landing/enterprise-supply", 0.11),
    ("/blog/inventory-guide", 0.16),
    ("/blog/logistics-kpis", 0.15),
    ("/blog/warehouse-automation", 0.14),
]

PRODUCT_PAGES = [
    "/products",
    "/products/wms-pro",
    "/products/demand-planner",
    "/products/barcode-kit",
    "/products/track-sensor",
    "/features",
    "/case-studies",
]

COMMERCIAL_PAGES = ["/pricing", "/cart", "/request-quote"]
CHECKOUT_PAGES = ["/checkout", "/demo-booking"]
SUPPORT_PAGES = ["/support", "/docs/api", "/about", "/contact", "/login"]

ORDER_VALUES = {
    "wms_pro": [499.00, 999.00, 1499.00, 2499.00],
    "hardware": [189.00, 279.00, 420.00, 680.00],
    "demo": [0.00],
}

EXTERNAL_REFERRERS = {
    "google": "https://www.google.com/",
    "bing": "https://www.bing.com/",
    "linkedin": "https://www.linkedin.com/",
    "meta": "https://www.facebook.com/",
    "youtube": "https://www.youtube.com/",
    "g2.com": "https://www.g2.com/products/novacart-supply/reviews",
    "supplychaindigest.com": "https://www.supplychaindigest.com/articles/top-wms",
    "partner-portal": "https://partners.novacart.example/directory",
    "newsletter": "",
    "automation": "",
    "direct": "",
}


def weighted_choice(rng: random.Random, items: list[tuple[Any, float]]) -> Any:
    values = [x[0] for x in items]
    weights = [x[1] for x in items]
    return rng.choices(values, weights=weights, k=1)[0]


def format_local_iso(dt_utc: datetime, offset_minutes: int) -> str:
    tz = timezone(timedelta(minutes=offset_minutes))
    return dt_utc.astimezone(tz).isoformat(timespec="seconds")


def random_ip(rng: random.Random, prefix_override: str | None = None) -> str:
    if prefix_override:
        return f"{prefix_override}.{rng.randint(1, 254)}"
    return f"{rng.randint(11, 223)}.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"


def build_dirty_url(rng: random.Random, path: str, source: str, medium: str, campaign: str) -> str:
    """Occasionally inject realistic URL messiness (uppercase, trailing slash, tracking params, http)."""
    scheme = "https"
    host = "www.novacart.example"
    url_path = path

    r = rng.random()
    if r < 0.04:
        scheme = "http"
    if r < 0.07:
        host = "NovaCart.Example"
    if path != "/" and rng.random() < 0.14:
        url_path = path + "/"
    if rng.random() < 0.05:
        url_path = url_path.upper() if rng.random() < 0.4 else url_path.title()

    query_parts = []
    if medium not in ("(none)", "organic") and rng.random() < 0.65:
        query_parts.append(f"utm_source={source}")
        query_parts.append(f"utm_medium={medium}")
        if campaign not in ("(not set)", "(direct)"):
            query_parts.append(f"utm_campaign={campaign}")
    if source == "google" and medium == "cpc" and rng.random() < 0.45:
        query_parts.append(f"gclid=GCL{rng.randint(100000, 999999)}")
    if source == "meta" and rng.random() < 0.55:
        query_parts.append(f"fbclid=FB{rng.randint(100000, 999999)}")

    query = ("?" + "&".join(query_parts)) if query_parts else ""
    return f"{scheme}://{host}{url_path}{query}"


def generate_fixture_events(start_event_num: int) -> tuple[list[dict[str, Any]], int]:
    """Create 12 deterministic named test-fixture user journeys for unit tests & manual verification."""
    rows: list[dict[str, Any]] = []
    ev_num = start_event_num

    def add_ev(
        ts_local: str,
        tz_name: str,
        user_id: str,
        client_id: str,
        ev_type: str,
        url: str,
        ref: str,
        utm_src: str,
        utm_med: str,
        utm_camp: str,
        device: str,
        os_name: str,
        browser: str,
        ua: str,
        country: str,
        ip: str,
        load_ms: int,
        scroll: int,
        rev: str = "0.00",
        order_id: str = "",
        explicit_event_id: str | None = None,
    ) -> None:
        nonlocal ev_num
        eid = explicit_event_id if explicit_event_id else f"EVT-{ev_num:07d}"
        if not explicit_event_id:
            ev_num += 1
        rows.append({
            "event_id": eid,
            "event_timestamp_local": ts_local,
            "visitor_timezone": tz_name,
            "user_id": user_id,
            "client_id": client_id,
            "event_type": ev_type,
            "page_url": url,
            "referrer_url": ref,
            "utm_source": utm_src,
            "utm_medium": utm_med,
            "utm_campaign": utm_camp,
            "device_category": device,
            "os_name": os_name,
            "browser_name": browser,
            "user_agent": ua,
            "country_code": country,
            "ip_address": ip,
            "page_load_ms": load_ms,
            "scroll_depth_pct": scroll,
            "revenue_usd": rev,
            "order_id": order_id,
        })

    win_ua = USER_AGENTS[("Desktop", "Windows", "Chrome")]
    mac_ua = USER_AGENTS[("Desktop", "macOS", "Safari")]
    ios_ua = USER_AGENTS[("Mobile", "iOS", "Mobile Safari")]

    # FIXTURE 1: IST (+05:30) midnight date-boundary crossing (2026-08-15 local = 2026-08-14 UTC)
    add_ev("2026-08-15T01:15:00+05:30", "Asia/Kolkata", "USR-FIX-01", "CLI-FIX-01", "page_view",
           "https://www.novacart.example/", "https://www.google.com/", "google", "organic", "(not set)",
           "Desktop", "Windows", "Chrome", win_ua, "IN", "103.21.45.10", 840, 62)
    add_ev("2026-08-15T01:22:30+05:30", "Asia/Kolkata", "USR-FIX-01", "CLI-FIX-01", "page_view",
           "https://www.novacart.example/products/wms-pro", "https://www.novacart.example/", "google", "organic", "(not set)",
           "Desktop", "Windows", "Chrome", win_ua, "IN", "103.21.45.10", 910, 78)
    add_ev("2026-08-15T01:30:00+05:30", "Asia/Kolkata", "USR-FIX-01", "CLI-FIX-01", "page_view",
           "https://www.novacart.example/pricing", "https://www.novacart.example/products/wms-pro", "google", "organic", "(not set)",
           "Desktop", "Windows", "Chrome", win_ua, "IN", "103.21.45.10", 720, 90)

    # FIXTURE 2: PDT (-07:00) late-night crossing into next UTC calendar day (2026-08-14 local = 2026-08-15 UTC)
    add_ev("2026-08-14T22:50:00-07:00", "America/Los_Angeles", "USR-FIX-02", "CLI-FIX-02", "page_view",
           "https://www.novacart.example/landing/enterprise-supply?utm_source=linkedin&utm_medium=paid_social&utm_campaign=ops_leaders_q3",
           "https://www.linkedin.com/", "linkedin", "paid_social", "ops_leaders_q3",
           "Desktop", "macOS", "Safari", mac_ua, "US", "172.56.11.42", 1120, 70)
    add_ev("2026-08-14T23:04:00-07:00", "America/Los_Angeles", "USR-FIX-02", "CLI-FIX-02", "page_view",
           "https://www.novacart.example/case-studies", "https://www.novacart.example/landing/enterprise-supply",
           "linkedin", "paid_social", "ops_leaders_q3",
           "Desktop", "macOS", "Safari", mac_ua, "US", "172.56.11.42", 950, 81)

    # FIXTURE 3: 31-minute inactivity gap -> must split into EXACTLY 2 sessions
    add_ev("2026-08-16T10:00:00+00:00", "UTC", "USR-FIX-03", "CLI-FIX-03", "page_view",
           "https://www.novacart.example/", "", "direct", "(none)", "(direct)",
           "Desktop", "Windows", "Chrome", win_ua, "GB", "82.14.99.21", 680, 45)
    add_ev("2026-08-16T10:10:00+00:00", "UTC", "USR-FIX-03", "CLI-FIX-03", "page_view",
           "https://www.novacart.example/features", "https://www.novacart.example/", "direct", "(none)", "(direct)",
           "Desktop", "Windows", "Chrome", win_ua, "GB", "82.14.99.21", 730, 58)
    add_ev("2026-08-16T10:41:00+00:00", "UTC", "USR-FIX-03", "CLI-FIX-03", "page_view",
           "https://www.novacart.example/pricing", "", "direct", "(none)", "(direct)",
           "Desktop", "Windows", "Chrome", win_ua, "GB", "82.14.99.21", 690, 65)
    add_ev("2026-08-16T10:46:00+00:00", "UTC", "USR-FIX-03", "CLI-FIX-03", "page_view",
           "https://www.novacart.example/request-quote", "https://www.novacart.example/pricing", "direct", "(none)", "(direct)",
           "Desktop", "Windows", "Chrome", win_ua, "GB", "82.14.99.21", 810, 72)

    # FIXTURE 4: Exactly 30-minute (1800s) boundary gap -> must stay in 1 session
    add_ev("2026-08-17T14:00:00+02:00", "Europe/Berlin", "USR-FIX-04", "CLI-FIX-04", "page_view",
           "https://www.novacart.example/products", "https://www.google.com/", "google", "organic", "(not set)",
           "Desktop", "Windows", "Chrome", win_ua, "DE", "91.64.22.18", 880, 50)
    add_ev("2026-08-17T14:30:00+02:00", "Europe/Berlin", "USR-FIX-04", "CLI-FIX-04", "page_view",
           "https://www.novacart.example/products/demand-planner", "https://www.novacart.example/products", "google", "organic", "(not set)",
           "Desktop", "Windows", "Chrome", win_ua, "DE", "91.64.22.18", 920, 66)

    # FIXTURE 5: Single-page quick bounce (1 pageview, low scroll)
    add_ev("2026-08-18T09:15:00+00:00", "UTC", "USR-FIX-05", "CLI-FIX-05", "page_view",
           "https://www.novacart.example/blog/inventory-guide/", "https://www.google.com/", "google", "organic", "(not set)",
           "Mobile", "iOS", "Mobile Safari", ios_ua, "US", "174.198.40.12", 2450, 18)

    # FIXTURE 6: Single-page engaged reader (1 pageview, high scroll) -> classic bounce = 1, GA4 engaged = 1
    add_ev("2026-08-18T11:20:00+05:30", "Asia/Kolkata", "USR-FIX-06", "CLI-FIX-06", "page_view",
           "https://www.novacart.example/blog/logistics-kpis", "https://www.linkedin.com/", "linkedin", "social", "(not set)",
           "Desktop", "macOS", "Safari", mac_ua, "IN", "49.36.102.77", 1040, 88)

    # FIXTURE 7: Full 5-stage funnel converter with revenue
    funnel_steps = [
        ("2026-08-19T15:00:00-04:00", "page_view", "https://www.novacart.example/landing/summer-promo", "https://www.google.com/", 890, 72, "0.00", ""),
        ("2026-08-19T15:02:15-04:00", "page_view", "https://www.novacart.example/products/wms-pro", "https://www.novacart.example/landing/summer-promo", 940, 84, "0.00", ""),
        ("2026-08-19T15:05:40-04:00", "page_view", "https://www.novacart.example/pricing", "https://www.novacart.example/products/wms-pro", 780, 91, "0.00", ""),
        ("2026-08-19T15:08:20-04:00", "add_to_cart", "https://www.novacart.example/cart", "https://www.novacart.example/pricing", 650, 80, "0.00", ""),
        ("2026-08-19T15:10:05-04:00", "begin_checkout", "https://www.novacart.example/checkout", "https://www.novacart.example/cart", 710, 95, "0.00", ""),
        ("2026-08-19T15:13:50-04:00", "purchase", "https://www.novacart.example/order-confirmation", "https://www.novacart.example/checkout", 600, 100, "1499.00", "ORD-FIX-9001"),
    ]
    for ts, ev_t, url, ref, lms, scr, rev, oid in funnel_steps:
        add_ev(ts, "America/New_York", "USR-FIX-07", "CLI-FIX-07", ev_t, url, ref,
               "google", "cpc", "q3_brand_search", "Desktop", "Windows", "Chrome", win_ua,
               "US", "98.114.23.5", lms, scr, rev, oid)

    # FIXTURE 8: Known bot user-agent (Googlebot)
    bot_ua = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
    for i, path in enumerate(["/", "/products", "/pricing", "/blog/inventory-guide", "/robots.txt"]):
        add_ev(f"2026-08-20T03:00:{i*5:02d}+00:00", "UTC", "USR-FIX-08", "CLI-FIX-08", "page_view",
               f"https://www.novacart.example{path}", "", "direct", "(none)", "(direct)",
               "Bot", "Unknown", "Googlebot", bot_ua, "US", "66.249.66.12", 180, 0)

    # FIXTURE 9: Disguised normal UA bursting 15 requests in 3 seconds -> high_frequency_burst
    for i in range(15):
        sec = i // 5
        add_ev(f"2026-08-21T04:12:0{sec}+00:00", "UTC", "USR-FIX-09", "CLI-FIX-09", "page_view",
               f"https://www.novacart.example/products/wms-pro", "", "direct", "(none)", "(direct)",
               "Desktop", "Windows", "Chrome", win_ua, "DE", "195.201.44.88", 120, 0)

    # FIXTURE 10: Suspicious security probe path (/.env, /wp-login.php)
    add_ev("2026-08-21T05:00:00+00:00", "UTC", "USR-FIX-10", "CLI-FIX-10", "page_view",
           "https://www.novacart.example/.env", "", "direct", "(none)", "(direct)",
           "Desktop", "Windows", "Chrome", win_ua, "BR", "177.88.14.9", 45, 0)
    add_ev("2026-08-21T05:00:04+00:00", "UTC", "USR-FIX-10", "CLI-FIX-10", "page_view",
           "https://www.novacart.example/wp-login.php", "", "direct", "(none)", "(direct)",
           "Desktop", "Windows", "Chrome", win_ua, "BR", "177.88.14.9", 52, 0)

    # FIXTURE 11: Exact duplicate event_id (should be deduplicated by ETL)
    dup_id = "EVT-FIX-DUP-001"
    add_ev("2026-08-22T12:00:00+08:00", "Asia/Singapore", "USR-FIX-11", "CLI-FIX-11", "page_view",
           "http://NovaCart.Example/Products/WMS-Pro/?utm_source=Google&fbclid=XYZ999",
           "https://www.google.com/", "Google", "Organic", "(not set)",
           "Desktop", "Windows", "Chrome", win_ua, "SG", "118.200.55.14", 980, 74, explicit_event_id=dup_id)
    add_ev("2026-08-22T12:00:00+08:00", "Asia/Singapore", "USR-FIX-11", "CLI-FIX-11", "page_view",
           "http://NovaCart.Example/Products/WMS-Pro/?utm_source=Google&fbclid=XYZ999",
           "https://www.google.com/", "Google", "Organic", "(not set)",
           "Desktop", "Windows", "Chrome", win_ua, "SG", "118.200.55.14", 980, 74, explicit_event_id=dup_id)

    # FIXTURE 12: Missing user_id (anonymous visitor falling back to client_id) + negative load time
    add_ev("2026-08-22T16:30:00+09:00", "Asia/Tokyo", "", "CLI-FIX-12", "page_view",
           "https://www.novacart.example/pricing/", "https://www.g2.com/", "g2.com", "referral", "(not set)",
           "Desktop", "macOS", "Safari", mac_ua, "JP", "133.106.19.4", -250, 55)
    add_ev("2026-08-22T16:34:00+09:00", "Asia/Tokyo", "", "CLI-FIX-12", "page_view",
           "https://www.novacart.example/demo-booking", "https://www.novacart.example/pricing", "g2.com", "referral", "(not set)",
           "Desktop", "macOS", "Safari", mac_ua, "JP", "133.106.19.4", 860, 82)

    return rows, ev_num


def generate_dataset(num_human_sessions: int = 5800, num_bot_sessions: int = 420) -> list[dict[str, Any]]:
    rng = random.Random(SEED)
    start_dt = datetime.fromisoformat(ANALYSIS_START_DATE + "T00:00:00+00:00")
    end_dt = datetime.fromisoformat(ANALYSIS_END_DATE + "T23:59:59+00:00")
    total_days = (end_dt.date() - start_dt.date()).days + 1

    # Pool of human users (mix of returning & single-visit users)
    num_unique_users = int(num_human_sessions * 0.56)
    users = []
    for i in range(1, num_unique_users + 1):
        cc, _cname, tz_name, _off_str, off_min, _w = weighted_choice(
            rng, [(c, c[5]) for c in COUNTRY_TZ_CONFIG]
        )
        device_tuple = weighted_choice(rng, DEVICE_WEIGHTS)
        users.append({
            "user_id": f"USR-{i:05d}",
            "client_id": f"CLI-{i:05d}",
            "country": cc,
            "tz_name": tz_name,
            "offset_min": off_min,
            "device": device_tuple,
            "ip": random_ip(rng),
        })

    rows: list[dict[str, Any]] = []
    event_counter = 1
    order_counter = 10001

    # Realistic growth trend across Q3 + weekday lift (Mon-Fri higher B2B/ops traffic)
    day_weights = []
    for d in range(total_days):
        day_dt = start_dt + timedelta(days=d)
        weekday = day_dt.weekday()
        w = 1.18 if weekday < 5 else 0.62
        # Gentle upward trend from July to September + mid-August promo campaign spike
        trend = 1.0 + 0.004 * d
        if 38 <= d <= 52:
            trend += 0.24  # Summer promo peak
        day_weights.append((d, w * trend))

    # Diurnal activity weights by visitor LOCAL hour (peaks 9am-12pm and 14pm-17pm, evening dip)
    hour_weights = [
        (0, 0.25), (1, 0.16), (2, 0.12), (3, 0.10), (4, 0.12), (5, 0.20),
        (6, 0.40), (7, 0.72), (8, 1.15), (9, 1.55), (10, 1.72), (11, 1.68),
        (12, 1.35), (13, 1.48), (14, 1.65), (15, 1.60), (16, 1.42), (17, 1.18),
        (18, 0.92), (19, 0.80), (20, 0.74), (21, 0.65), (22, 0.50), (23, 0.36),
    ]

    # Pre-build deterministic human sessions
    for s_idx in range(num_human_sessions):
        # Power-law-like returning user bias
        if rng.random() < 0.58:
            user = users[rng.randint(0, int(len(users) * 0.42))]
        else:
            user = users[rng.randint(0, len(users) - 1)]

        day_offset = weighted_choice(rng, day_weights)
        local_hour = weighted_choice(rng, hour_weights)
        local_min = rng.randint(0, 59)
        local_sec = rng.randint(0, 59)

        local_tz = timezone(timedelta(minutes=user["offset_min"]))
        local_start = datetime(
            (start_dt + timedelta(days=day_offset)).year,
            (start_dt + timedelta(days=day_offset)).month,
            (start_dt + timedelta(days=day_offset)).day,
            local_hour,
            local_min,
            local_sec,
            tzinfo=local_tz,
        )
        cur_utc = local_start.astimezone(timezone.utc)

        # Traffic source
        src_tuple = weighted_choice(rng, [(ts, ts[4]) for ts in TRAFFIC_SOURCES])
        _channel, source, medium, campaign, _w, bounce_mod, conv_mod = src_tuple
        device_cat, os_name, browser = user["device"]
        ua = USER_AGENTS[user["device"]]

        # Mobile has higher bounce & lower conversion than Desktop
        dev_bounce_mod = 0.14 if device_cat == "Mobile" else (0.05 if device_cat == "Tablet" else -0.04)
        dev_conv_mod = 0.62 if device_cat == "Mobile" else (0.85 if device_cat == "Tablet" else 1.20)

        landing_path = weighted_choice(rng, LANDING_PAGES)
        # Blog landings bounce more often
        blog_bounce_mod = 0.19 if landing_path.startswith("/blog/") else 0.0
        base_bounce_prob = max(0.12, min(0.84, 0.40 + bounce_mod + dev_bounce_mod + blog_bounce_mod))

        is_bounce = rng.random() < base_bounce_prob
        prev_url = EXTERNAL_REFERRERS.get(source, "")

        # Decide journey path (funnel progression)
        journey: list[tuple[str, str, str, str]] = []  # (path, event_type, rev, order_id)
        if is_bounce:
            journey.append((landing_path, "page_view", "0.00", ""))
        else:
            journey.append((landing_path, "page_view", "0.00", ""))
            # Stage 2: Product/Content View (approx 84% of non-bounce sessions reach stage 2)
            if rng.random() < 0.84:
                n_prod = rng.choices([1, 2, 3], weights=[0.56, 0.31, 0.13])[0]
                for p in rng.sample(PRODUCT_PAGES, k=n_prod):
                    journey.append((p, "page_view", "0.00", ""))

                # Stage 3: Pricing / Cart (approx 52% of stage 2)
                if rng.random() < min(0.75, 0.50 * conv_mod):
                    comm_page = rng.choices(COMMERCIAL_PAGES, weights=[0.55, 0.25, 0.20])[0]
                    ev_t = "add_to_cart" if comm_page == "/cart" else "page_view"
                    journey.append((comm_page, ev_t, "0.00", ""))
                    if comm_page == "/pricing" and rng.random() < 0.42:
                        journey.append(("/cart", "add_to_cart", "0.00", ""))

                    # Stage 4: Checkout / Demo Start (approx 46% of stage 3)
                    if rng.random() < min(0.70, 0.45 * dev_conv_mod):
                        is_ecommerce = any(x[0] == "/cart" for x in journey) or rng.random() < 0.58
                        chk_page = "/checkout" if is_ecommerce else "/demo-booking"
                        journey.append((chk_page, "begin_checkout", "0.00", ""))

                        # Stage 5: Conversion (approx 44% of checkout starts -> realistic ~3-5% overall)
                        if rng.random() < min(0.72, 0.42 * conv_mod * dev_conv_mod):
                            if chk_page == "/checkout":
                                bucket = "wms_pro" if rng.random() < 0.62 else "hardware"
                                rev = f"{rng.choice(ORDER_VALUES[bucket]):.2f}"
                                oid = f"ORD-{order_counter:06d}"
                                order_counter += 1
                                journey.append(("/order-confirmation", "purchase", rev, oid))
                            else:
                                journey.append(("/thank-you", "generate_lead", "0.00", ""))
            else:
                # Non-funnel browse (support, docs, about, contact)
                for p in rng.sample(SUPPORT_PAGES, k=rng.randint(1, 2)):
                    journey.append((p, "page_view", "0.00", ""))

        for idx, (path, ev_type, rev, oid) in enumerate(journey):
            if idx > 0:
                # Realistic dwell gap between 20 sec and 8 min
                gap = rng.randint(22, 420)
                cur_utc += timedelta(seconds=gap)

            # Corrupt ~3% of load times with negative or null or extreme values
            base_load = 1350 if device_cat == "Mobile" else 880
            if path.startswith("/blog/"):
                base_load += 220
            load_ms: Any = int(max(180, rng.gauss(base_load, 260)))
            dq_load_r = rng.random()
            if dq_load_r < 0.007:
                load_ms = -rng.randint(50, 900)
            elif dq_load_r < 0.015:
                load_ms = ""
            elif dq_load_r < 0.020:
                load_ms = rng.randint(18000, 45000)

            scroll = rng.randint(5, 38) if (is_bounce and rng.random() < 0.72) else rng.randint(35, 100)
            if rng.random() < 0.012:
                scroll = 130  # Out-of-range test anomaly

            # ~1.8% anonymous missing user_id (client_id present)
            uid = "" if rng.random() < 0.018 else user["user_id"]
            # ~1.2% missing referrer even on external traffic
            ref_val = "" if rng.random() < 0.012 else prev_url

            dirty_url = build_dirty_url(rng, path, source, medium, campaign)
            # Inconsistent casing in UTM columns ~4%
            u_src = source.upper() if rng.random() < 0.02 else source
            u_med = medium.upper() if rng.random() < 0.02 else medium

            # Occasional blank campaign / whitespace noise
            u_camp = f" {campaign} " if rng.random() < 0.02 else campaign

            row = {
                "event_id": f"EVT-{event_counter:07d}",
                "event_timestamp_local": format_local_iso(cur_utc, user["offset_min"]),
                "visitor_timezone": user["tz_name"],
                "user_id": uid,
                "client_id": user["client_id"],
                "event_type": ev_type,
                "page_url": dirty_url,
                "referrer_url": ref_val,
                "utm_source": u_src,
                "utm_medium": u_med,
                "utm_campaign": u_camp,
                "device_category": device_cat,
                "os_name": os_name,
                "browser_name": browser,
                "user_agent": ua,
                "country_code": user["country"],
                "ip_address": user["ip"],
                "page_load_ms": load_ms,
                "scroll_depth_pct": scroll,
                "revenue_usd": rev,
                "order_id": oid,
            }
            rows.append(row)
            event_counter += 1
            prev_url = f"https://www.novacart.example{path}"

            # Inject ~0.8% exact duplicate event rows
            if rng.random() < 0.008:
                rows.append(dict(row))

    # Generate bot traffic sessions (known UAs, burst scrapers, security probes)
    bot_paths = ["/", "/products", "/products/wms-pro", "/pricing", "/blog/inventory-guide", "/blog/logistics-kpis", "/robots.txt"]
    probe_paths = ["/.env", "/wp-login.php", "/xmlrpc.php"]

    for b_idx in range(1, num_bot_sessions + 1):
        day_offset = rng.randint(0, total_days - 1)
        hour = rng.randint(0, 23)
        base_utc = start_dt + timedelta(days=day_offset, hours=hour, minutes=rng.randint(0, 59), seconds=rng.randint(0, 59))
        bot_mode = rng.choices(["known_ua", "burst", "probe"], weights=[0.66, 0.22, 0.12])[0]
        bot_uid = f"USR-BOT-{b_idx:04d}"
        bot_cid = f"CLI-BOT-{b_idx:04d}"

        if bot_mode == "known_ua":
            bot_name, bot_ua, bot_ip = rng.choice(BOT_PROFILES)
            n_hits = rng.randint(1, 7)
            for h in range(n_hits):
                ts_utc = base_utc + timedelta(seconds=h * rng.randint(2, 18))
                rows.append({
                    "event_id": f"EVT-{event_counter:07d}",
                    "event_timestamp_local": ts_utc.isoformat(timespec="seconds"),
                    "visitor_timezone": "UTC",
                    "user_id": bot_uid,
                    "client_id": bot_cid,
                    "event_type": "page_view",
                    "page_url": f"https://www.novacart.example{rng.choice(bot_paths)}",
                    "referrer_url": "",
                    "utm_source": "direct",
                    "utm_medium": "(none)",
                    "utm_campaign": "(direct)",
                    "device_category": "Bot",
                    "os_name": "Unknown",
                    "browser_name": bot_name,
                    "user_agent": bot_ua,
                    "country_code": rng.choice(["US", "DE", "SG", "GB"]),
                    "ip_address": bot_ip,
                    "page_load_ms": rng.randint(80, 280),
                    "scroll_depth_pct": 0,
                    "revenue_usd": "0.00",
                    "order_id": "",
                })
                event_counter += 1
        elif bot_mode == "burst":
            # Disguised Chrome UA sending 12-18 hits in ~4 seconds
            ua = USER_AGENTS[("Desktop", "Linux", "Firefox")]
            ip = random_ip(rng, "195.201.44")
            n_hits = rng.randint(12, 18)
            for h in range(n_hits):
                ts_utc = base_utc + timedelta(seconds=h // 4)
                rows.append({
                    "event_id": f"EVT-{event_counter:07d}",
                    "event_timestamp_local": ts_utc.isoformat(timespec="seconds"),
                    "visitor_timezone": "UTC",
                    "user_id": bot_uid,
                    "client_id": bot_cid,
                    "event_type": "page_view",
                    "page_url": f"https://www.novacart.example{rng.choice(PRODUCT_PAGES)}",
                    "referrer_url": "",
                    "utm_source": "direct",
                    "utm_medium": "(none)",
                    "utm_campaign": "(direct)",
                    "device_category": "Desktop",
                    "os_name": "Linux",
                    "browser_name": "Firefox",
                    "user_agent": ua,
                    "country_code": rng.choice(["US", "DE", "BR"]),
                    "ip_address": ip,
                    "page_load_ms": rng.randint(70, 200),
                    "scroll_depth_pct": 0,
                    "revenue_usd": "0.00",
                    "order_id": "",
                })
                event_counter += 1
        else:
            # Security probe hitting /.env or /wp-login.php
            ua = USER_AGENTS[("Desktop", "Windows", "Chrome")]
            ip = random_ip(rng, "185.220.101")
            for p in rng.sample(probe_paths, k=rng.randint(1, 2)):
                rows.append({
                    "event_id": f"EVT-{event_counter:07d}",
                    "event_timestamp_local": base_utc.isoformat(timespec="seconds"),
                    "visitor_timezone": "UTC",
                    "user_id": bot_uid,
                    "client_id": bot_cid,
                    "event_type": "page_view",
                    "page_url": f"https://www.novacart.example{p}",
                    "referrer_url": "",
                    "utm_source": "direct",
                    "utm_medium": "(none)",
                    "utm_campaign": "(direct)",
                    "device_category": "Desktop",
                    "os_name": "Windows",
                    "browser_name": "Chrome",
                    "user_agent": ua,
                    "country_code": rng.choice(["BR", "DE", "IN"]),
                    "ip_address": ip,
                    "page_load_ms": rng.randint(25, 90),
                    "scroll_depth_pct": 0,
                    "revenue_usd": "0.00",
                    "order_id": "",
                })
                event_counter += 1

    # Inject 8 future-dated corrupt events (beyond ANALYSIS_END_DATE cutoff)
    for f_idx in range(1, 9):
        rows.append({
            "event_id": f"EVT-FUTURE-{f_idx:03d}",
            "event_timestamp_local": f"2027-03-0{f_idx}T12:00:00+00:00",
            "visitor_timezone": "UTC",
            "user_id": f"USR-BAD-{f_idx:02d}",
            "client_id": f"CLI-BAD-{f_idx:02d}",
            "event_type": "page_view",
            "page_url": "https://www.novacart.example/",
            "referrer_url": "",
            "utm_source": "direct",
            "utm_medium": "(none)",
            "utm_campaign": "(direct)",
            "device_category": "Desktop",
            "os_name": "Windows",
            "browser_name": "Chrome",
            "user_agent": USER_AGENTS[("Desktop", "Windows", "Chrome")],
            "country_code": "US",
            "ip_address": "10.0.0.1",
            "page_load_ms": 500,
            "scroll_depth_pct": 10,
            "revenue_usd": "0.00",
            "order_id": "",
        })

    # Inject 6 malformed timestamp rows
    for m_idx in range(1, 7):
        rows.append({
            "event_id": f"EVT-BADTS-{m_idx:03d}",
            "event_timestamp_local": "NOT-A-TIMESTAMP" if m_idx % 2 else "",
            "visitor_timezone": "UTC",
            "user_id": f"USR-BADTS-{m_idx:02d}",
            "client_id": f"CLI-BADTS-{m_idx:02d}",
            "event_type": "page_view",
            "page_url": "https://www.novacart.example/",
            "referrer_url": "",
            "utm_source": "direct",
            "utm_medium": "(none)",
            "utm_campaign": "(direct)",
            "device_category": "Desktop",
            "os_name": "Windows",
            "browser_name": "Chrome",
            "user_agent": USER_AGENTS[("Desktop", "Windows", "Chrome")],
            "country_code": "US",
            "ip_address": "10.0.0.2",
            "page_load_ms": 600,
            "scroll_depth_pct": 15,
            "revenue_usd": "0.00",
            "order_id": "",
        })

    # Append deterministic named fixture rows
    fixture_rows, _ = generate_fixture_events(event_counter)
    rows.extend(fixture_rows)

    # Deliberately shuffle slightly so pipeline must sort properly by (visitor_key, event_timestamp_utc)
    rng.shuffle(rows)
    return rows


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rows = generate_dataset()
    with RAW_EVENTS_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RAW_CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Generated {len(rows):,} raw web events -> {RAW_EVENTS_FILE}")


if __name__ == "__main__":
    main()
