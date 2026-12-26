import unittest

from agents.runtime import AGENT_RUNTIME_STATUS, cross_feed_consistency, freshness_monitor, source_registry


class SPXReadOnlyRuntimeTests(unittest.TestCase):
    def test_only_three_initial_agents_are_implemented_read_only(self):
        self.assertEqual(set(AGENT_RUNTIME_STATUS), {
            "SOURCE_REGISTRY", "FRESHNESS_MONITOR", "CROSS_FEED_CONSISTENCY"
        })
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

    def test_every_result_remains_read_only(self):
        results = [
            source_registry([]),
            freshness_monitor([], "2026-12-26T10:00:00Z"),
            cross_feed_consistency([]),
        ]
        for result in results:
            self.assertEqual(result["mode"], "READ_ONLY")
            self.assertEqual(result["scope"], {"index": "SPX", "options": "SPXW", "expiration": "0DTE"})
            self.assertIs(result["execution_enabled"], False)


if __name__ == "__main__":
    unittest.main()
