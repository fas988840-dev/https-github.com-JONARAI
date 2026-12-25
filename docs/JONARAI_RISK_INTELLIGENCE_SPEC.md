# JONARAI Risk Intelligence — Bilingual Implementation Specification

Status: design baseline for implementation and validation. Execution mode: read-only / simulation only. No broker orders, live trade execution, or automatic deployment.

## 1. Architectural decision
Risk management is an independent subsystem inside JONARAI Adaptive Brain. Strategy modules may propose a setup and thesis invalidation, but cannot override the Risk Governor. The Governor has final veto authority.

Pipeline: Market Data Validation → Strategy Signal → Strategy-specific Guard → Unified Stop & Profit Engines → Risk Governor → Read-only / Paper Simulation Decision.

A quality score of 91–100 is a setup-quality threshold, not a probability of profit. Missing or invalid required input overrides the score and produces NO TRADE.

## 2. Eight strategy-specific guards
1. Breakout Guard / False Breakout Invalidation Guard — define range and thesis invalidation before entry; require close/acceptance confirmation; detect confirmed return into range; never widen allowed loss.
2. Volatility Guard / Volatility Expansion Guard — compare current and baseline volatility, measure move extension and bid/ask spread, reject late signals and unacceptably costly contracts.
3. Gamma Guard / Gamma Exposure Risk Guard — monitor sourced Gamma Flip and Gamma walls; use distance and price confirmation; a wall touch alone is not an exit signal.
4. Exhaustion Guard / Reversal Sentinel — require structural swing failure and corroboration; CVD divergence alone is insufficient; invalidate beyond the structural thesis level.
5. VWAP Guard / VWAP Stability Guard — measure reclaim, hold duration, retest and distance; detect repeated chop; invalidate a failed reclaim/retest.
6. Confluence Guard / Signal Conflict Firewall — validate SVP-SR, Order Flow and Price Action freshness, timestamps and direction; material conflict or unsynchronized feeds means NO TRADE.
7. Opening Guard / Opening Shock Protector — monitor opening volatility and quote stability; require a defined opening range and retest; prevent repeated entries after failed opening signals.
8. Theta Guard / Theta & Contract Risk Monitor — monitor option bid/ask, executable-side quotes, Delta, Gamma, Theta, Vega, IV, liquidity and time remaining; stale or incomplete contract data blocks decisions.

Each guard returns PASS, WATCH, VETO, or DATA_INVALID, plus reason codes, evidence timestamps, strategy ID and version. Missing values must never default silently.

## 3. Unified Stop Engine
- Initial Stop: thesis invalidation level set before simulation entry.
- Structural Stop: last confirmed structure consistent with the original thesis.
- Dynamic Trailing Stop: may tighten according to confirmed structure; must never widen maximum allowed loss.
- Emergency Exit: transition to EXIT_REQUIRED / HALT on invalid data, lost connectivity, unpriceable contract, or abnormal conditions.

Store two separate values: spx_thesis_invalidation and spxw_contract_stop. SPX index level must never be treated as SPXW option premium. Contract valuation uses timestamped contract quotes and conservative executable-side pricing (bid for liquidation of a long option), with spread and slippage assumptions recorded.

## 4. Profit Intelligence Engine
Five components: Profit Detection, Profit Lock, Dynamic Trail, Reversal Exit, Giveback Monitor. Giveback is measured from peak open P&L and evaluated relative to contract volatility, spread, liquidity and quote freshness. Small random retracements must not trigger an exit. Calculations are net of modeled commissions, spread and slippage.

## 5. Risk Governor — hard veto rules
Veto new simulated entries on missing, stale, crossed, invalid or unsynchronized required data; unacceptable spread or insufficient liquidity; no valid thesis invalidation and contract-level stop; material strategy confirmation conflict; simulated loss limit reached; unavailable broker/data connection; or unvalidated contract identity, expiry, multiplier or quote.

The configured $50 test loss limit is a simulation control threshold, not a guarantee of maximum realized loss. No real orders are permitted. Governor state is fail-closed: UNKNOWN is not PASS.

## 6. Strategy-level isolation and audit
Keep metrics separate by strategy, strategy version, market regime, contract expiry and test cohort. Persist signal inputs, source timestamps, guard results, stop changes, profit giveback, exit reason and modeled costs. Aggregate results must not hide a poorly performing strategy.

## 7. Acceptance tests
Metrics: Maximum Drawdown, Average Loss, Profit Giveback, Stop Efficiency, Slippage, False Exit Rate, Missed Opportunity, Net Expectancy.

Required tests: missing feed; stale feed; timestamp skew; crossed quotes; wide spread; low liquidity; Gamma wall touch without price confirmation; false breakout; early reversal; VWAP chop; opening shock; theta decay; SPX/SPXW stop separation; stop widening attempt; governor veto override attempt; loss limit reached; giveback with spread expansion; reconnect after data loss.

Acceptance sequence: deterministic unit tests → historical replay → out-of-sample evaluation → paper simulation. No performance claim without reproducible fixtures and reports.

## 8. Bilingual dashboard requirements
Arabic is default (lang=ar, dir=rtl); English is available through a visible language switch (lang=en, dir=ltr). All user-facing labels, alerts, reason codes and status messages require both translations. Keep financial acronyms and canonical engine names stable. The dashboard is read-only and labels all sample/unknown values. It must never fabricate live market data.

## 9. Delivery boundaries
This specification and dashboard prototype do not establish that IBKR/OPRA feeds, live Greeks, Gamma exposure or execution controls are implemented. Those require separate source verification and automated tests. Do not deploy or merge to main until explicitly approved.
