import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "agents" / "spx_readonly_agents.json").read_text(encoding="utf-8"))

class SPXAgentCatalogTests(unittest.TestCase):
    def test_catalog_count_and_unique_ids(self):
        agents = CATALOG["agents"]
        self.assertEqual(CATALOG["agent_count"], 24)
        self.assertEqual(len(agents), 24)
        ids = [a["agent_id"] for a in agents]
        self.assertEqual(len(ids), len(set(ids)))

    def test_eight_domains_three_agents_each(self):
        domains = CATALOG["domains"]
        self.assertEqual(len(domains), 8)
        self.assertTrue(all(d["agent_count"] == 3 for d in domains))
        self.assertEqual({a["domain"] for a in CATALOG["agents"]}, {d["domain"] for d in domains})

    def test_every_agent_is_strictly_scoped_and_read_only(self):
        for agent in CATALOG["agents"]:
            with self.subTest(agent=agent["agent_id"]):
                self.assertEqual(agent["scope"], {"index": "SPX", "options": "SPXW", "expiration": "0DTE"})
                self.assertEqual(agent["mode"], "READ_ONLY")
                self.assertIs(agent["execution_enabled"], False)
                self.assertIn("FAIL_CLOSED", agent["failure_policy"])
                self.assertTrue(agent["input_contract"])
                self.assertTrue(agent["output_contract"])
                self.assertTrue(agent["acceptance_test"])

    def test_catalog_does_not_claim_production_readiness(self):
        self.assertEqual(CATALOG["status"], "SPECIFICATION_ONLY_NOT_PRODUCTION")
        self.assertIs(CATALOG["global_safety"]["orders_allowed"], False)
        self.assertIs(CATALOG["global_safety"]["brokerage_actions_allowed"], False)
        self.assertIs(CATALOG["global_safety"]["trade_recommendations_allowed"], False)
        self.assertIs(CATALOG["global_scope"]["other_assets_allowed"], False)

if __name__ == "__main__":
    unittest.main()
