# JONARAI SPX/SPXW Read-Only Agent Catalog

## Status
Specification-only catalog. These are **24 proposed agent contracts**, not deployed or production analytical agents.

## Strict scope
- Index: SPX only.
- Options: SPXW 0DTE only.
- Read-only observation, data-quality validation, provenance, and technical reporting.
- No brokerage actions, orders, trade simulation, trade recommendations, or entry/exit instructions.
- Missing, stale, conflicting, or unverified data must fail closed. Synthetic or delayed values must never be labelled live.

## Domains
Eight domains with three contracts each:
1. Data integrity
2. SPX market observation
3. SPXW chain quality
4. Volatility and Greeks
5. Positioning and flow observation
6. Governance and audit
7. Time and events
8. Reporting and QA

## Contract fields
Every agent defines a stable ID, domain, responsibility, exact SPX/SPXW/0DTE scope, input/output contract, READ_ONLY mode, disabled execution, fail-closed policy, and acceptance-test identifier.

## Implementation boundary
This file defines interfaces only. It does not claim that any data provider is connected, that Greeks/GEX/flow are available, or that these agents are implemented. A later implementation requires source-specific adapters, provenance, deterministic tests, and independent review.
