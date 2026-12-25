"""Deterministic, analysis-only risk controls for JONARAI.

This module does not connect to a broker, submit orders, or calculate live fills.
Missing/stale/untrusted inputs fail closed. Monetary limits are simulation
constraints, not guarantees of maximum real-world loss.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping, Optional


class Decision(str, Enum):
    ALLOW = "ALLOW"
    WATCH = "WATCH"
    NO_TRADE = "NO_TRADE"
    EXIT_SIMULATION = "EXIT_SIMULATION"


@dataclass(frozen=True)
class MarketSnapshot:
    data_valid: bool
    data_fresh: bool
    bid_ask_valid: bool
    synchronized: bool
    underlying_price: Optional[float] = None
    contract_mark: Optional[float] = None
    contract_bid: Optional[float] = None
    contract_ask: Optional[float] = None
    spread_pct: Optional[float] = None
    iv: Optional[float] = None
    theta: Optional[float] = None
    delta: Optional[float] = None
    gamma: Optional[float] = None
    vega: Optional[float] = None
    seconds_to_expiry: Optional[int] = None
    gamma_flip: Optional[float] = None
    gamma_wall: Optional[float] = None
    vwap: Optional[float] = None
    opening_range_complete: bool = False
    opening_range_high: Optional[float] = None
    opening_range_low: Optional[float] = None
    volatility_ratio: Optional[float] = None
    liquidity_ok: bool = False


@dataclass(frozen=True)
class StrategySignal:
    strategy: str
    direction: str
    entry_thesis_valid: bool
    invalidation_level: Optional[float]
    structural_level: Optional[float]
    confirmation_count: int = 0
    required_confirmations: int = 1
    breakout_reentered_range: bool = False
    move_extended: bool = False
    momentum_confirmed: bool = False
    reversal_confirmed: bool = False
    vwap_reclaim_held: bool = False
    signal_conflict: bool = False
    opening_retest_confirmed: bool = False
    contract_response_weak: bool = False


@dataclass(frozen=True)
class RiskConfig:
    max_simulated_loss_usd: float = 50.0
    max_spread_pct: float = 8.0
    min_seconds_to_expiry: int = 120
    max_volatility_ratio: float = 3.0
    min_confirmations: int = 2


@dataclass
class RiskAssessment:
    decision: Decision
    strategy: str
    reasons: list[str] = field(default_factory=list)
    stop_reference: Optional[float] = None
    profit_actions: list[str] = field(default_factory=list)
    mode: str = "ANALYSIS_ONLY"


class StrategyRiskGuard:
    """Eight strategy-specific guards; each returns explicit veto reasons."""

    def __init__(self, config: RiskConfig | None = None):
        self.config = config or RiskConfig()

    def _global_vetoes(self, m: MarketSnapshot) -> list[str]:
        reasons = []
        if not m.data_valid: reasons.append("DATA_INVALID")
        if not m.data_fresh: reasons.append("DATA_STALE")
        if not m.bid_ask_valid: reasons.append("BID_ASK_INVALID")
        if not m.synchronized: reasons.append("TIMESTAMP_MISMATCH")
        if not m.liquidity_ok: reasons.append("LIQUIDITY_UNVERIFIED")
        if m.spread_pct is None or m.spread_pct > self.config.max_spread_pct:
            reasons.append("SPREAD_UNACCEPTABLE")
        return reasons

    def evaluate(self, s: StrategySignal, m: MarketSnapshot) -> RiskAssessment:
        reasons = self._global_vetoes(m)
        if not s.entry_thesis_valid: reasons.append("ENTRY_THESIS_INVALID")
        if s.invalidation_level is None: reasons.append("MISSING_INVALIDATION_LEVEL")
        if s.direction not in {"CALL", "PUT"}: reasons.append("INVALID_DIRECTION")

        key = s.strategy.strip().lower()
        if key in {"false_breakout_trap", "breakout"}:
            if s.breakout_reentered_range: reasons.append("BREAKOUT_FAILED_REENTERED_RANGE")
            if not s.momentum_confirmed: reasons.append("BREAKOUT_NOT_CONFIRMED")
        elif key in {"volatility_explosion", "volatility"}:
            if s.move_extended: reasons.append("VOLATILITY_MOVE_EXTENDED")
            if m.volatility_ratio is None or m.volatility_ratio > self.config.max_volatility_ratio:
                reasons.append("VOLATILITY_SHOCK")
        elif key in {"gamma_intelligence", "gamma"}:
            if m.gamma_flip is None or m.gamma_wall is None: reasons.append("GAMMA_LEVELS_UNAVAILABLE")
            # Gamma levels are context only; touching a wall is not an exit trigger.
        elif key in {"exhaustion_reversal", "reversal"}:
            if not s.reversal_confirmed: reasons.append("REVERSAL_NOT_CONFIRMED")
        elif key in {"vwap_reclaim", "vwap"}:
            if m.vwap is None or not s.vwap_reclaim_held: reasons.append("VWAP_RECLAIM_NOT_HELD")
        elif key in {"triple_confluence", "confluence"}:
            if s.signal_conflict: reasons.append("SIGNAL_CONFLICT")
            if s.confirmation_count < max(self.config.min_confirmations, s.required_confirmations):
                reasons.append("CONFLUENCE_INCOMPLETE")
        elif key in {"opening_drive", "opening"}:
            if not m.opening_range_complete or not s.opening_retest_confirmed:
                reasons.append("OPENING_RANGE_OR_RETEST_UNCONFIRMED")
        elif key in {"theta_escape", "theta"}:
            if any(v is None for v in (m.theta, m.gamma, m.delta, m.iv, m.seconds_to_expiry)):
                reasons.append("CONTRACT_GREEKS_INCOMPLETE")
            if m.seconds_to_expiry is None or m.seconds_to_expiry < self.config.min_seconds_to_expiry:
                reasons.append("EXPIRY_TIME_TOO_SHORT")
            if s.contract_response_weak: reasons.append("CONTRACT_RESPONSE_WEAK")
        else:
            reasons.append("UNKNOWN_STRATEGY")

        decision = Decision.NO_TRADE if reasons else Decision.WATCH
        return RiskAssessment(decision, s.strategy, reasons, s.invalidation_level)

    @staticmethod
    def update_trailing_stop(current_stop: float, candidate_stop: float, direction: str) -> float:
        """A stop may tighten, never widen: CALL stop rises; PUT stop falls."""
        if direction == "CALL":
            return max(current_stop, candidate_stop)
        if direction == "PUT":
            return min(current_stop, candidate_stop)
        raise ValueError("direction must be CALL or PUT")


class DynamicStopIntelligence:
    """Tracks separate underlying invalidation and option-contract risk levels."""

    @staticmethod
    def references(signal: StrategySignal, contract_stop: Optional[float]) -> dict[str, Optional[float]]:
        return {
            "spx_invalidation": signal.invalidation_level,
            "spx_structural": signal.structural_level,
            "spxw_contract_stop": contract_stop,
        }

    @staticmethod
    def emergency_exit(m: MarketSnapshot) -> bool:
        return not (m.data_valid and m.data_fresh and m.bid_ask_valid and m.synchronized and m.liquidity_ok)


class ProfitIntelligence:
    """Simulation-only profit giveback monitor; no order actions are emitted."""

    @staticmethod
    def assess(peak_pnl_usd: float, current_pnl_usd: float, spread_pct: Optional[float],
               reversal_confirmed: bool, max_giveback_pct: float = 30.0) -> list[str]:
        actions = []
        if peak_pnl_usd <= 0:
            return actions
        giveback_pct = max(0.0, (peak_pnl_usd - current_pnl_usd) / peak_pnl_usd * 100)
        if reversal_confirmed:
            actions.append("SIMULATION_EXIT_REVERSAL_CONFIRMED")
        if spread_pct is None:
            actions.append("HOLD_DECISION_DATA_UNAVAILABLE")
        elif giveback_pct >= max_giveback_pct and spread_pct <= 8.0:
            actions.append("SIMULATION_PROFIT_PROTECTION_REVIEW")
        return actions


class RiskGovernor:
    """Final fail-closed authority for analysis and paper-test decisions."""

    def __init__(self, config: RiskConfig | None = None):
        self.guards = StrategyRiskGuard(config)
        self.config = config or RiskConfig()
        self.paused = False

    def evaluate(self, signal: StrategySignal, market: MarketSnapshot,
                 simulated_session_loss_usd: float = 0.0) -> RiskAssessment:
        if self.paused:
            return RiskAssessment(Decision.NO_TRADE, signal.strategy, ["RISK_GOVERNOR_PAUSED"])
        if simulated_session_loss_usd >= self.config.max_simulated_loss_usd:
            self.paused = True
            return RiskAssessment(Decision.NO_TRADE, signal.strategy, ["SIMULATED_LOSS_LIMIT_REACHED"])
        return self.guards.evaluate(signal, market)
