# JONARAI — SPX Read-Only Remediation

## Branch
`safety/spx-readonly-dashboard` (isolated from `main`).

## Scope
- Index: SPX only.
- Options: SPXW 0DTE only.
- Display and health/status endpoints only.
- No brokerage connection, order submission, order modification, cancellation, or trade simulation.
- No synthetic, fallback, or delayed value may be represented as a live quote.

## Changes in this branch
- Replace the legacy paper-trading API with a status-only FastAPI surface.
- Remove `/run` and `/resume` routes.
- Remove random option-premium generation, trailing-stop simulation, and yfinance fallback.
- Replace the old dashboard's trade controls with explicit SPX/SPXW scope and feed-status labels.
- Remove unused database and market-data dependencies from this preview.
- Add unit tests for scope restriction and absence of execution routes.

## Current data status
All market-data components return `NOT_CONNECTED`. This is intentional until a supported provider is independently configured and verified. The dashboard must not imply that live data is available.

## Validation
Run:
```bash
python -m unittest discover -s tests -v
```

## Deployment / merge
No deployment was performed. This branch must remain separate from `main` until its diff and test results are reviewed.
