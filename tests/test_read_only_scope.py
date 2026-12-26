import unittest

from api import app, health, status


class ReadOnlyScopeTests(unittest.TestCase):
    def test_health_disables_execution(self):
        result = health()
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["mode"], "READ_ONLY")
        self.assertIs(result["execution_enabled"], False)

    def test_scope_is_strictly_spx_spxw_0dte(self):
        result = status()
        self.assertEqual(result["scope"], {
            "index": "SPX",
            "options": "SPXW",
            "expiration": "0DTE",
        })

    def test_all_external_data_sources_fail_closed(self):
        result = status()
        for field in ("market_data", "options_chain", "options_flow", "greeks", "gamma"):
            self.assertEqual(result[field], "NOT_CONNECTED")
        self.assertIs(result["execution_enabled"], False)

    def test_no_trade_or_resume_routes_exist(self):
        paths = {route.path for route in app.routes}
        self.assertNotIn("/run", paths)
        self.assertNotIn("/resume", paths)

    def test_no_order_routes_exist(self):
        paths = {route.path for route in app.routes}
        forbidden = {"/order", "/orders", "/buy", "/sell", "/cancel"}
        self.assertTrue(paths.isdisjoint(forbidden))


if __name__ == "__main__":
    unittest.main()
