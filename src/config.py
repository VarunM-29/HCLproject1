"""Shared configuration and business rules for Website Traffic & User Behaviour Analysis."""

from pathlib import Path
import re

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
POWERBI_DATA_DIR = DATA_DIR / "powerbi"
REPORTS_DIR = PROJECT_ROOT / "reports"
DASHBOARD_DIR = PROJECT_ROOT / "dashboard"
SQL_DIR = PROJECT_ROOT / "sql"
DOCS_DIR = PROJECT_ROOT / "docs"

RAW_EVENTS_FILE = RAW_DIR / "raw_web_events.csv"
CLEAN_EVENTS_FILE = PROCESSED_DIR / "clean_web_events.csv"
FACT_SESSIONS_FILE = PROCESSED_DIR / "fact_sessions.csv"

# Sessionisation rule: new session starts if inactivity gap > 30 minutes (1800 seconds)
SESSION_TIMEOUT_SECONDS = 1800

# Classic single-page bounce vs. engaged single-page (GA4-inspired companion metric)
ENGAGED_SESSION_MIN_SECONDS = 10

# Date window for synthetic dataset (90 days: Q3 2026)
ANALYSIS_START_DATE = "2026-07-01"
ANALYSIS_END_DATE = "2026-09-28"
DATA_CUTOFF_UTC = "2026-09-29T23:59:59+00:00"

# Canonical site domain
CANONICAL_HOST = "www.novacart.example"

# Bot detection patterns
KNOWN_BOT_UA_REGEX = re.compile(
    r"(bot|crawler|spider|slurp|scraper|headlesschrome|phantomjs|selenium|"
    r"python-requests|python-urllib|curl/|wget/|scrapy|ahrefsbot|semrushbot|"
    r"mj12bot|dotbot|bytespider|gptbot|claudebot|uptime|pingdom|httpclient)",
    re.IGNORECASE,
)

SUSPICIOUS_PATHS = {
    "/.env",
    "/wp-login.php",
    "/wp-admin",
    "/phpmyadmin",
    "/xmlrpc.php",
    "/.git/config",
    "/admin/config.php",
}

# Bot burst detection threshold: >= 10 events in a rolling 10-second window (or avg > 2 req/sec across >= 10 events)
BOT_BURST_MIN_EVENTS = 10
BOT_BURST_WINDOW_SECONDS = 10

# Tracking query params stripped during URL canonicalisation
TRACKING_QUERY_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "fbclid",
    "gclid",
    "msclkid",
    "ref",
    "_ga",
}

# Page catalogue: path -> (page_title, page_category, funnel_stage_num, funnel_stage_name)
# Funnel stages:
#   1 = Landing / Entry
#   2 = Product / Content View
#   3 = Pricing / Cart
#   4 = Checkout / Demo Start
#   5 = Conversion (Order / Demo Confirmed)
#   0 = Non-funnel / Support / Bot Target
PAGE_CATALOGUE = {
    "/": ("Home Page", "Home", 1, "Landing"),
    "/landing/summer-promo": ("Summer Promo Landing", "Campaign Landing", 1, "Landing"),
    "/landing/enterprise-supply": ("Enterprise Supply Chain Landing", "Campaign Landing", 1, "Landing"),
    "/blog/inventory-guide": ("Inventory Optimization Guide", "Blog", 1, "Landing"),
    "/blog/logistics-kpis": ("10 Essential Logistics KPIs", "Blog", 1, "Landing"),
    "/blog/warehouse-automation": ("Warehouse Automation Trends", "Blog", 1, "Landing"),
    "/products": ("All Products", "Product", 2, "Product View"),
    "/products/wms-pro": ("WMS Pro Platform", "Product", 2, "Product View"),
    "/products/demand-planner": ("Demand Planner Suite", "Product", 2, "Product View"),
    "/products/barcode-kit": ("Smart Barcode Hardware Kit", "Product", 2, "Product View"),
    "/products/track-sensor": ("IoT Fleet Track Sensor", "Product", 2, "Product View"),
    "/features": ("Platform Features", "Product", 2, "Product View"),
    "/case-studies": ("Customer Case Studies", "Content", 2, "Product View"),
    "/about": ("About NovaCart Supply", "Company", 0, "Non-Funnel"),
    "/pricing": ("Pricing & Plans", "Commercial", 3, "Pricing / Cart"),
    "/cart": ("Shopping Cart", "Commercial", 3, "Pricing / Cart"),
    "/request-quote": ("Request Custom Quote", "Commercial", 3, "Pricing / Cart"),
    "/checkout": ("Checkout", "Conversion Flow", 4, "Checkout Start"),
    "/demo-booking": ("Book Live Demo", "Conversion Flow", 4, "Checkout Start"),
    "/order-confirmation": ("Order Confirmation", "Conversion", 5, "Conversion"),
    "/thank-you": ("Demo Request Confirmed", "Conversion", 5, "Conversion"),
    "/support": ("Help & Support Center", "Support", 0, "Non-Funnel"),
    "/docs/api": ("Developer API Docs", "Documentation", 0, "Non-Funnel"),
    "/login": ("Customer Portal Login", "Account", 0, "Non-Funnel"),
    "/contact": ("Contact Sales", "Company", 0, "Non-Funnel"),
    "/robots.txt": ("Robots TXT", "System", 0, "Non-Funnel"),
    "/.env": ("Blocked Probe (.env)", "Security Probe", 0, "Non-Funnel"),
    "/wp-login.php": ("Blocked Probe (wp-login)", "Security Probe", 0, "Non-Funnel"),
    "/xmlrpc.php": ("Blocked Probe (xmlrpc)", "Security Probe", 0, "Non-Funnel"),
}

FUNNEL_STAGES = [
    (1, "Landing"),
    (2, "Product View"),
    (3, "Pricing / Cart"),
    (4, "Checkout Start"),
    (5, "Conversion"),
]

# Country -> (country_name, iana_tz, utc_offset_str, offset_minutes, traffic_weight)
COUNTRY_TZ_CONFIG = [
    ("IN", "India", "Asia/Kolkata", "+05:30", 330, 0.24),
    ("US", "United States", "America/New_York", "-04:00", -240, 0.22),
    ("US", "United States", "America/Los_Angeles", "-07:00", -420, 0.12),
    ("GB", "United Kingdom", "Europe/London", "+01:00", 60, 0.11),
    ("DE", "Germany", "Europe/Berlin", "+02:00", 120, 0.09),
    ("SG", "Singapore", "Asia/Singapore", "+08:00", 480, 0.08),
    ("JP", "Japan", "Asia/Tokyo", "+09:00", 540, 0.06),
    ("AU", "Australia", "Australia/Sydney", "+10:00", 600, 0.05),
    ("BR", "Brazil", "America/Sao_Paulo", "-03:00", -180, 0.03),
]

# Channel -> list of (source, medium, campaign, weight, bounce_modifier, conv_modifier)
TRAFFIC_SOURCES = [
    ("Organic Search", "google", "organic", "(not set)", 0.26, 0.00, 1.10),
    ("Organic Search", "bing", "organic", "(not set)", 0.05, 0.02, 0.95),
    ("Paid Search", "google", "cpc", "q3_brand_search", 0.09, -0.10, 1.55),
    ("Paid Search", "google", "cpc", "q3_wms_nonbrand", 0.07, 0.03, 1.20),
    ("Paid Search", "bing", "cpc", "q3_wms_nonbrand", 0.03, 0.04, 1.00),
    ("Direct", "direct", "(none)", "(direct)", 0.16, -0.05, 1.25),
    ("Paid Social", "linkedin", "paid_social", "ops_leaders_q3", 0.07, 0.08, 0.85),
    ("Paid Social", "meta", "paid_social", "retargeting_cart", 0.04, 0.05, 1.35),
    ("Organic Social", "linkedin", "social", "(not set)", 0.04, 0.10, 0.65),
    ("Organic Social", "youtube", "social", "product_tours", 0.03, 0.07, 0.70),
    ("Email", "newsletter", "email", "july_digest", 0.03, -0.08, 1.40),
    ("Email", "newsletter", "email", "aug_feature_drop", 0.03, -0.09, 1.45),
    ("Email", "automation", "email", "cart_abandon_seq", 0.02, -0.15, 2.10),
    ("Referral", "g2.com", "referral", "(not set)", 0.04, -0.11, 1.65),
    ("Referral", "supplychaindigest.com", "referral", "(not set)", 0.02, 0.02, 0.90),
    ("Referral", "partner-portal", "referral", "q3_partner", 0.02, -0.07, 1.30),
]

# Channel grouping map for normalization
CHANNEL_MAP = {
    "organic": "Organic Search",
    "cpc": "Paid Search",
    "ppc": "Paid Search",
    "paid_search": "Paid Search",
    "paid_social": "Paid Social",
    "social": "Organic Social",
    "email": "Email",
    "referral": "Referral",
    "(none)": "Direct",
    "none": "Direct",
    "": "Direct",
}

RAW_CSV_COLUMNS = [
    "event_id",
    "event_timestamp_local",
    "visitor_timezone",
    "user_id",
    "client_id",
    "event_type",
    "page_url",
    "referrer_url",
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "device_category",
    "os_name",
    "browser_name",
    "user_agent",
    "country_code",
    "ip_address",
    "page_load_ms",
    "scroll_depth_pct",
    "revenue_usd",
    "order_id",
]
