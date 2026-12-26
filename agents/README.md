# JONARAI SPX/SPXW Read-Only Agent Catalog

## Status
The catalog defines 24 agent contracts. Three deterministic data-quality agents now have an initial read-only implementation:
- `SOURCE_REGISTRY`
- `FRESHNESS_MONITOR`
- `CROSS_FEED_CONSISTENCY`\n- `SPX_QUOTE_MONITOR`\n- `SPX_SESSION_CONTEXT`\n- `SPX_LEVELS_OBSERVER`

The remaining 18 agents are specification-only. No agent is a trading system, and no market-data provider is connected by this runtime.

## Strict scope
- Index: SPX only.
- Options: SPXW 0DTE only.
- Read-only observation, data-quality validation, provenance, and technical reporting.
- No brokerage actions, orders, trade simulation, trade recommendations, or entry/exit instructions.
- Missing, stale, conflicting, or unverified data must fail closed. Synthetic or delayed values must never be labelled live.

## Runtime behavior
The six implemented agents are pure deterministic functions. They do not make network calls, connect to brokers, persist credentials, or initiate actions. They accept supplied metadata/observations and return structured PASS/BLOCKED diagnostics.
- Source registry requires exact scope, verification marker, evidence identifier, and timezone-aware verification timestamp.
- Freshness monitor requires timezone-aware ISO timestamps and an explicit evaluation time.
- Cross-feed consistency compares same-field values across distinct source IDs and uses explicit numeric tolerances.\n- SPX quote monitor validates supplied bid/ask/last fields and rejects crossed or invalid values; it does not fetch quotes.\n- Session context validates an externally supplied, verified calendar label and timestamp; it never infers market hours.\n- Levels observer reports distances to externally supplied, evidenced SPX reference levels; it does not create signals or recommendations.

The API endpoint `/agents/status` reports implementation maturity separately from provider connectivity. It must not be interpreted as proof of live data.

## Contract fields
Every catalog agent defines a stable ID, domain, responsibility, exact SPX/SPXW/0DTE scope, input/output contract, READ_ONLY mode, disabled execution, fail-closed policy, and acceptance-test identifier.

## Implementation boundary
This is a staged read-only data-quality implementation, not production market analytics. Provider-specific adapters, independent provenance verification, additional agent implementations, and integration tests remain outstanding.
