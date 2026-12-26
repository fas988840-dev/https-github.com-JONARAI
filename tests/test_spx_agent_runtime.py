import unittest

from agents.runtime import (
    AGENT_RUNTIME_STATUS,
    cross_feed_consistency,
    freshness_monitor,
    source_registry,
    spx_quote_monitor,
    spx_session_context,
    spx_levels_observer,
)


class SPXReadOnlyRuntimeTests(unittest.TestCase):
    def test_six_agents_are_implemented_read_only(self):
        expected = {
            "SOURCE_REGISTRY", "FRESHNESS_MONITOR", "CROSS_FEED_CONSISTENCY",
            "SPX_QUOTE_MONITOR", "SPX_SESSION_CONTEXT", "SPX_LEVELS_OBSERVER",
        }
        self.assertEqual(set(AGENT_RUNTIME_STATUS), expected)
        self.assertTrue(all(v == "IMPLEMENTED_READ_ONLY" for v in AGENT_RUNTIME_STATUS.values()))

    def test_source_registry_requires_scope_and_verifiable_evidence(self):
        valid = {
            "source_id": "feed-a",
            "scope": {"index": "SPX", "options": "SPXW", "expiration": "0DTE"},
            "verification_status": "VERIFIED",
            "evidence_id": "audit-123",
            "verified_at": "2026-12-26T10:00:00Z",
        }
        self.assertEqual(source_registry([valid])["status"], "PASS")
        invalid = dict(valid, scope={"index": "SPY", "options": "SPY", "expiration": "0DTE"})
        self.assertEqual(source_registry([invalid])["status"], "BLOCKED")
        self.assertEqual(source_registry([dict(valid, evidence_id="")])["status"], "BLOCKED")

    def test_freshness_monitor_passes_fresh_and_blocks_stale_or_naive(self):
        now = "2026-12-26T10:00:10Z"
        fresh = [{"source_id": "a", "observed_at": "2026-12-26T10:00:05Z"}]
        stale = [{"source_id": "a", "observed_at": "2026-12-26T09:59:00Z"}]
        naive = [{"source_id": "a", "observed_at": "2026-12-26T10:00:05"}]
        self.assertEqual(freshness_monitor(fresh, now)["status"], "PASS")
        self.assertEqual(freshness_monitor(stale, now)["status"], "BLOCKED")
        self.assertEqual(freshness_monitor(naive, now)["status"], "BLOCKED")

    def test_cross_feed_consistency_reports_conflicts(self):
        aligned = [
            {"source_id": "a", "field": "spx_level", "value": 6000.0},
            {"source_id": "b", "field": "spx_level", "value": 6000.2},
        ]
        conflict = [
            {"source_id": "a", "field": "spx_level", "value": 6000.0},
            {"source_id": "b", "field": "spx_level", "value": 6002.0},
        ]
        self.assertEqual(cross_feed_consistency(aligned, {"spx_level": 0.5})["status"], "PASS")
        self.assertEqual(cross_feed_consistency(conflict, {"spx_level": 0.5})["status"], "BLOCKED")

    def test_spx_quote_monitor_validates_fields_and_market_order(self):
        valid = {
            "source_id": "feed",
            "observed_at": "2026-12-26T10:00:00Z",
            "bid": 6000,
            "ask": 6001,
            "last": 6000.5,
        }
        self.assertEqual(spx_quote_monitor(valid)["status"], "PASS")
        self.assertEqual(spx_quote_monitor(dict(valid, bid=6002))["status"], "BLOCKED")
        self.assertEqual(spx_quote_monitor(dict(valid, last=float("nan")))["status"], "BLOCKED")

    def test_session_context_requires_verified_external_calendar(self):
        session = {
            "session_label": "REGULAR",
            "calendar_source": "calendar-v1",
            "observed_at": "2026-12-26T10:00:00Z",
            "calendar_verified": True,
        }
        self.assertEqual(spx_session_context(session)["status"], "PASS")
        self.assertEqual(spx_session_context(dict(session, calendar_verified=False))["status"], "BLOCKED")
        self.assertEqual(spx_session_context(dict(session, session_label="OPEN_NOW"))["status"], "BLOCKED")

    def test_levels_observer_reports_distance_without_signals(self):
        levels = [{"level_id": "R1", "value": 6010, "source_id": "feed", "evidence_id": "ref-1"}]
        result = spx_levels_observer(6000, levels)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["levels"][0]["distance_points"], 10)
        self.assertNotIn("signal", result)
        self.assertEqual(
            spx_levels_observer(6000, [dict(levels[0], evidence_id="")])["status"],
            "BLOCKED",
        )

    def test_every_result_remains_read_only(self):
        results = [
            source_registry([]),
            freshness_monitor([], "2026-12-26T10:00:00Z"),
            cross_feed_consistency([]),
            spx_quote_monitor({
                "source_id": "demo", "observed_at": "2026-12-26T10:00:00Z",
                "bid": 1, "ask": 2, "last": 1.5,
            }),
            spx_session_context({
                "session_label": "UNKNOWN", "calendar_source": "test-calendar",
                "observed_at": "2026-12-26T10:00:00Z", "calendar_verified": True,
            }),
            spx_levels_observer(6000, [{
                "level_id": "L1", "value": 5995, "source_id": "test", "evidence_id": "e1",
            }]),
        ]
        for result in results:
            self.assertEqual(result["mode"], "READ_ONLY")
            self.assertEqual(result["scope"], {
                "index": "SPX", "options": "SPXW", "expiration": "0DTE",
            })
            self.assertIs(result["execution_enabled"], False)


if __name__ == "__main__":
    unittest.main()
