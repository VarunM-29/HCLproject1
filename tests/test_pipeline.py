"""Unit & integration tests covering all Project 28 acceptance criteria and edge cases."""

from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path

from src.config import CLEAN_EVENTS_FILE, FACT_SESSIONS_FILE, REPORTS_DIR
from src.verify_reconciliation import run_reconciliation


def _load(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class TestWebsiteTrafficPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.events = _load(CLEAN_EVENTS_FILE)
        cls.sessions = _load(FACT_SESSIONS_FILE)
        cls.dq = json.loads((REPORTS_DIR / "data_quality_metrics.json").read_text(encoding="utf-8"))

    def _visitor_sessions(self, visitor_key: str) -> list[dict[str, str]]:
        return [s for s in self.sessions if s["visitor_key"] == visitor_key]

    def _visitor_events(self, visitor_key: str) -> list[dict[str, str]]:
        return [e for e in self.events if e["visitor_key"] == visitor_key]

    def test_no_duplicate_event_or_session_ids(self) -> None:
        eids = [e["event_id"] for e in self.events]
        sids = [s["session_id"] for s in self.sessions]
        self.assertEqual(len(eids), len(set(eids)), "Duplicate event_id found in clean_web_events.csv")
        self.assertEqual(len(sids), len(set(sids)), "Duplicate session_id found in fact_sessions.csv")

    def test_timezone_midnight_crossing_ist(self) -> None:
        sess = self._visitor_sessions("USR-FIX-01")
        self.assertEqual(len(sess), 1, "IST midnight crossing should remain 1 session")
        self.assertEqual(sess[0]["session_date_local"], "2026-08-15")
        self.assertEqual(sess[0]["session_date_utc"], "2026-08-14")
        self.assertEqual(sess[0]["tz_date_shifted"], "1")

    def test_timezone_date_crossing_pdt(self) -> None:
        sess = self._visitor_sessions("USR-FIX-02")
        self.assertEqual(len(sess), 1, "PDT late-night crossing should remain 1 session")
        self.assertEqual(sess[0]["session_date_local"], "2026-08-14")
        self.assertEqual(sess[0]["session_date_utc"], "2026-08-15")
        self.assertEqual(sess[0]["tz_date_shifted"], "1")

    def test_31min_gap_splits_into_two_sessions(self) -> None:
        sess = self._visitor_sessions("USR-FIX-03")
        self.assertEqual(len(sess), 2, "31-min inactivity gap must split into exactly 2 sessions")
        self.assertEqual([int(s["event_count"]) for s in sess], [2, 2])

    def test_exact_30min_boundary_stays_one_session(self) -> None:
        sess = self._visitor_sessions("USR-FIX-04")
        self.assertEqual(len(sess), 1, "Exact 1800s boundary gap should stay in 1 session")
        self.assertEqual(int(sess[0]["session_duration_sec"]), 1800)

    def test_single_page_bounce_and_engaged_distinction(self) -> None:
        quick = self._visitor_sessions("USR-FIX-05")
        self.assertEqual(len(quick), 1)
        self.assertEqual(quick[0]["is_bounce"], "1")
        self.assertEqual(quick[0]["is_engaged_session"], "0")

        engaged = self._visitor_sessions("USR-FIX-06")
        self.assertEqual(len(engaged), 1)
        self.assertEqual(engaged[0]["is_bounce"], "1")
        self.assertEqual(engaged[0]["is_engaged_session"], "1")

    def test_full_funnel_converter(self) -> None:
        sess = self._visitor_sessions("USR-FIX-07")
        self.assertEqual(len(sess), 1)
        s = sess[0]
        self.assertEqual(s["is_bounce"], "0")
        self.assertEqual(s["reached_landing"], "1")
        self.assertEqual(s["reached_product"], "1")
        self.assertEqual(s["reached_pricing_cart"], "1")
        self.assertEqual(s["reached_checkout"], "1")
        self.assertEqual(s["is_converted"], "1")
        self.assertEqual(float(s["revenue_usd"]), 1499.00)

    def test_bot_detection_all_three_rules(self) -> None:
        bot_ua = self._visitor_sessions("USR-FIX-08")
        self.assertEqual(bot_ua[0]["is_bot"], "1")
        self.assertEqual(bot_ua[0]["bot_reason"], "known_bot_ua")

        bot_burst = self._visitor_sessions("USR-FIX-09")
        self.assertEqual(bot_burst[0]["is_bot"], "1")
        self.assertEqual(bot_burst[0]["bot_reason"], "high_frequency_burst")

        bot_probe = self._visitor_sessions("USR-FIX-10")
        self.assertEqual(bot_probe[0]["is_bot"], "1")
        self.assertEqual(bot_probe[0]["bot_reason"], "suspicious_path")

    def test_duplicate_event_id_deduplicated_and_url_cleaned(self) -> None:
        evs = self._visitor_events("USR-FIX-11")
        self.assertEqual(len(evs), 1, "Duplicate EVT-FIX-DUP-001 must be dropped")
        self.assertEqual(evs[0]["canonical_url"], "https://www.novacart.example/products/wms-pro")

    def test_missing_user_id_fallback_and_negative_load_cleaned(self) -> None:
        evs = self._visitor_events("ANON::CLI-FIX-12")
        self.assertEqual(len(evs), 2)
        self.assertEqual(evs[0]["is_identified_user"], "0")
        self.assertEqual(evs[0]["page_load_ms"], "", "Negative load time should be cleaned to null")

    def test_scroll_depth_and_load_time_bounds(self) -> None:
        for e in self.events:
            sd = int(e["scroll_depth_pct"])
            self.assertGreaterEqual(sd, 0)
            self.assertLessEqual(sd, 100)
            if e["page_load_ms"] != "":
                lms = int(e["page_load_ms"])
                self.assertGreater(lms, 0)
                self.assertLessEqual(lms, 15000)

    def test_python_vs_sql_zero_discrepancy(self) -> None:
        report = run_reconciliation()
        self.assertEqual(report["overall_status"], "PASS")
        for check in report["reconciliation_checks"]:
            self.assertEqual(check["status"], "PASS", f"Mismatch on {check['metric']}: {check}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
