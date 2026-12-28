"""One-command cross-platform runner for Website Traffic & User Behaviour Analysis (Project 28).

Works on Windows, macOS, and Linux using ONLY Python 3.10+ standard library (zero pip installs needed).

Usage:
    python run_all.py           # Run full ETL, SQL reconciliation, reports, dashboard build & tests
    python run_all.py --serve   # Same as above, then serve dashboard at http://127.0.0.1:8000
    python run_all.py --skip-gen  # Reuse existing data/raw/raw_web_events.csv
"""

from __future__ import annotations

import argparse
import functools
import http.server
import socketserver
import sys
import unittest
import webbrowser
from pathlib import Path

from src import build_dashboard, clean_and_sessionise, generate_raw_data, generate_reports, verify_reconciliation
from src.config import DASHBOARD_DIR


def main() -> int:
    if sys.version_info < (3, 10):
        print(f"ERROR: Python 3.10+ is required (found {sys.version.split()[0]}).", file=sys.stderr)
        return 1

    parser = argparse.ArgumentParser(description="Run Project 28 end-to-end analytics pipeline.")
    parser.add_argument("--skip-gen", action="store_true", help="Skip regenerating raw clickstream CSV.")
    parser.add_argument("--skip-tests", action="store_true", help="Skip running unittest suite.")
    parser.add_argument("--serve", action="store_true", help="Start local HTTP server for dashboard after build.")
    parser.add_argument("--port", type=int, default=8000, help="Port for --serve (default: 8000).")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser with --serve.")
    args = parser.parse_args()

    print("=" * 68)
    print("Project 28: Website Traffic & User Behaviour Analysis")
    print("=" * 68)

    if not args.skip_gen:
        print("\n[1/6] Generating reproducible raw clickstream dataset...")
        generate_raw_data.main()
    else:
        print("\n[1/6] Skipping raw data generation (reusing existing CSV).")

    print("\n[2/6] Running cleaning, bot filtering, TZ normalisation & sessionisation...")
    clean_and_sessionise.main()

    print("\n[3/6] Cross-verifying Python ETL vs. SQL window functions (LAG + SUM OVER)...")
    verify_reconciliation.main()

    print("\n[4/6] Generating Data Quality Report & Executive Insights Summary...")
    generate_reports.main()

    print("\n[5/6] Building self-contained interactive HTML dashboard...")
    build_dashboard.main()

    if not args.skip_tests:
        print("\n[6/6] Running automated unit & integration test suite...")
        root = Path(__file__).resolve().parent
        loader = unittest.TestLoader()
        suite = loader.discover(start_dir=str(root / "tests"))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        if not result.wasSuccessful():
            print("\nERROR: One or more tests failed.", file=sys.stderr)
            return 1
    else:
        print("\n[6/6] Skipping test suite.")

    dashboard_url = (DASHBOARD_DIR / "index.html").resolve().as_uri()
    print("\n" + "=" * 68)
    print("SUCCESS: All pipeline stages completed cleanly.")
    print(f"  Dashboard (offline file) : {dashboard_url}")
    print("  Reports                  : reports/data_quality_report.md, reports/insights_summary.md")
    print("  20-Visitor Hand Check    : reports/manual_verification_20_sessions.md")
    print("=" * 68)

    if args.serve:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DASHBOARD_DIR))
        url = f"http://127.0.0.1:{args.port}"
        socketserver.TCPServer.allow_reuse_address = True
        with socketserver.TCPServer(("127.0.0.1", args.port), handler) as httpd:
            print(f"\nServing interactive dashboard at {url} (press Ctrl+C to stop)")
            if not args.no_browser:
                try:
                    webbrowser.open(url)
                except Exception:
                    pass
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                print("\nServer stopped.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
