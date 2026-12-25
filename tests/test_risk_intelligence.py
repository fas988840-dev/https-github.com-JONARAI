import unittest
from jonarai.risk_intelligence import (
    Decision, DynamicStopIntelligence, MarketSnapshot, ProfitIntelligence,
    RiskGovernor, StrategyRiskGuard, StrategySignal,
)


def good_market(**overrides):
    values = dict(data_valid=True, data_fresh=True, bid_ask_valid=True,
                  synchronized=True, spread_pct=2.0, liquidity_ok=True,
                  volatility_ratio=1.2, gamma_flip=6000, gamma_wall=6050,
                  vwap=6020, opening_range_complete=True, theta=-0.04,
                  gamma=0.02, delta=0.5, iv=0.18, seconds_to_expiry=900)
    values.update(overrides)
    return MarketSnapshot(**values)


def signal(strategy, **overrides):
    values = dict(strategy=strategy, direction="CALL", entry_thesis_valid=True,
                  invalidation_level=6010, structural_level=6012,
                  confirmation_count=3, required_confirmations=2,
                  momentum_confirmed=True, reversal_confirmed=True,
                  vwap_reclaim_held=True, opening_retest_confirmed=True)
    values.update(overrides)
    return StrategySignal(**values)


class RiskIntelligenceTests(unittest.TestCase):
    def test_stale_data_is_hard_veto(self):
        result = StrategyRiskGuard().evaluate(signal("breakout"), good_market(data_fresh=False))
        self.assertEqual(result.decision, Decision.NO_TRADE)
        self.assertIn("DATA_STALE", result.reasons)

    def test_breakout_reentry_veto(self):
        result = StrategyRiskGuard().evaluate(signal("breakout", breakout_reentered_range=True), good_market())
        self.assertIn("BREAKOUT_FAILED_REENTERED_RANGE", result.reasons)

    def test_reversal_requires_confirmation(self):
        result = StrategyRiskGuard().evaluate(signal("exhaustion_reversal", reversal_confirmed=False), good_market())
        self.assertIn("REVERSAL_NOT_CONFIRMED", result.reasons)

    def test_confluence_conflict_veto(self):
        result = StrategyRiskGuard().evaluate(signal("triple_confluence", signal_conflict=True), good_market())
        self.assertIn("SIGNAL_CONFLICT", result.reasons)

    def test_theta_requires_contract_data(self):
        result = StrategyRiskGuard().evaluate(signal("theta_escape"), good_market(theta=None))
        self.assertIn("CONTRACT_GREEKS_INCOMPLETE", result.reasons)

    def test_stop_never_widens(self):
        self.assertEqual(StrategyRiskGuard.update_trailing_stop(100, 95, "CALL"), 100)
        self.assertEqual(StrategyRiskGuard.update_trailing_stop(100, 105, "PUT"), 100)

    def test_spx_and_contract_stops_are_separate(self):
        refs = DynamicStopIntelligence.references(signal("breakout"), 1.25)
        self.assertEqual(refs["spx_invalidation"], 6010)
        self.assertEqual(refs["spxw_contract_stop"], 1.25)

    def test_governor_pauses_at_simulated_loss_limit(self):
        governor = RiskGovernor()
        result = governor.evaluate(signal("breakout"), good_market(), simulated_session_loss_usd=50)
        self.assertEqual(result.decision, Decision.NO_TRADE)
        self.assertTrue(governor.paused)

    def test_profit_giveback_requires_spread_and_threshold(self):
        result = ProfitIntelligence.assess(100, 60, 2, False, 30)
        self.assertIn("SIMULATION_PROFIT_PROTECTION_REVIEW", result)


if __name__ == "__main__":
    unittest.main()
