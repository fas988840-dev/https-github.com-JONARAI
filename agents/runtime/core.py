"""Deterministic read-only checks. No network, broker, order, or trade actions."""

from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite
from typing import Any, Iterable

SCOPE = {"index": "SPX", "options": "SPXW", "expiration": "0DTE"}
AGENT_RUNTIME_STATUS = {
    "SOURCE_REGISTRY": "IMPLEMENTED_READ_ONLY",
    "FRESHNESS_MONITOR": "IMPLEMENTED_READ_ONLY",
    "CROSS_FEED_CONSISTENCY": "IMPLEMENTED_READ_ONLY",
    "SPX_QUOTE_MONITOR": "IMPLEMENTED_READ_ONLY",
    "SPX_SESSION_CONTEXT": "IMPLEMENTED_READ_ONLY",
    "SPX_LEVELS_OBSERVER": "IMPLEMENTED_READ_ONLY",
}


def _parse_aware_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _result(agent: str, status: str, issues: list[str], **details: Any) -> dict[str, Any]:
    return {
        "agent_id": agent,
        "status": status,
        "mode": "READ_ONLY",
        "scope": dict(SCOPE),
        "execution_enabled": False,
        "issues": issues,
        **details,
    }


def source_registry(sources: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Validate declared source metadata; never infer that a source is live."""
    issues: list[str] = []
    accepted: list[str] = []
    seen: set[str] = set()
    for item in sources:
        if not isinstance(item, dict):
            issues.append("INVALID_SOURCE_RECORD")
            continue
        source_id = item.get("source_id")
        if not isinstance(source_id, str) or not source_id.strip():
            issues.append("MISSING_SOURCE_ID")
            continue
        if source_id in seen:
            issues.append(f"DUPLICATE_SOURCE_ID:{source_id}")
            continue
        seen.add(source_id)
        if item.get("scope") != SCOPE:
            issues.append(f"OUT_OF_SCOPE:{source_id}")
            continue
        if (
            item.get("verification_status") == "VERIFIED"
            and item.get("evidence_id")
            and _parse_aware_timestamp(item.get("verified_at"))
        ):
            accepted.append(source_id)
        else:
            issues.append(f"UNVERIFIED_SOURCE:{source_id}")
    return _result(
        "SOURCE_REGISTRY", "PASS" if not issues else "BLOCKED", issues,
        declared_count=len(seen), verified_source_ids=accepted,
    )


def freshness_monitor(
    observations: Iterable[dict[str, Any]],
    now: str,
    max_age_seconds: int = 15,
    future_tolerance_seconds: int = 2,
) -> dict[str, Any]:
    """Check timestamp freshness. 'now' must be an explicit timezone-aware ISO timestamp."""
    issues: list[str] = []
    checked = 0
    current = _parse_aware_timestamp(now)
    if current is None:
        return _result("FRESHNESS_MONITOR", "BLOCKED", ["INVALID_NOW_TIMESTAMP"], checked_count=0)
    if max_age_seconds < 0 or future_tolerance_seconds < 0:
        return _result("FRESHNESS_MONITOR", "BLOCKED", ["INVALID_FRESHNESS_CONFIGURATION"], checked_count=0)
    for item in observations:
        checked += 1
        if not isinstance(item, dict):
            issues.append("INVALID_OBSERVATION")
            continue
        source_id = item.get("source_id", "UNKNOWN")
        observed = _parse_aware_timestamp(item.get("observed_at"))
        if observed is None:
            issues.append(f"INVALID_OR_MISSING_TIMESTAMP:{source_id}")
            continue
        age = (current - observed).total_seconds()
        if age < -future_tolerance_seconds:
            issues.append(f"FUTURE_TIMESTAMP:{source_id}")
        elif age > max_age_seconds:
            issues.append(f"STALE_DATA:{source_id}")
    return _result(
        "FRESHNESS_MONITOR", "PASS" if not issues else "BLOCKED", issues,
        checked_count=checked, max_age_seconds=max_age_seconds,
    )


def cross_feed_consistency(
    observations: Iterable[dict[str, Any]],
    numeric_tolerances: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compare same-field observations from distinct feeds; report conflicts only."""
    tolerances = numeric_tolerances or {}
    grouped: dict[str, list[tuple[str, Any]]] = {}
    issues: list[str] = []
    for item in observations:
        if not isinstance(item, dict):
            issues.append("INVALID_OBSERVATION")
            continue
        source_id, field, value = item.get("source_id"), item.get("field"), item.get("value")
        if not isinstance(source_id, str) or not source_id or not isinstance(field, str) or not field or value is None:
            issues.append("INCOMPLETE_OBSERVATION")
            continue
        grouped.setdefault(field, []).append((source_id, value))

    comparisons = 0
    for field, values in grouped.items():
        if len({source for source, _ in values}) < 2:
            continue
        comparisons += 1
        raw_values = [value for _, value in values]
        if all(isinstance(v, (int, float)) and not isinstance(v, bool) and isfinite(float(v)) for v in raw_values):
            tolerance = tolerances.get(field, 0.0)
            if not isinstance(tolerance, (int, float)) or not isfinite(float(tolerance)) or tolerance < 0:
                issues.append(f"INVALID_TOLERANCE:{field}")
            elif max(float(v) for v in raw_values) - min(float(v) for v in raw_values) > tolerance:
                issues.append(f"VALUE_CONFLICT:{field}")
        elif any(value != raw_values[0] for value in raw_values[1:]):
            issues.append(f"VALUE_CONFLICT:{field}")
    return _result(
        "CROSS_FEED_CONSISTENCY", "PASS" if not issues else "BLOCKED", issues,
        compared_field_count=comparisons,
    )


def spx_quote_monitor(quote: dict[str, Any]) -> dict[str, Any]:
    """Validate a supplied SPX quote snapshot; does not fetch or infer prices."""
    issues: list[str] = []
    required = ("source_id", "observed_at", "bid", "ask", "last")
    missing = [key for key in required if key not in quote or quote.get(key) is None]
    if missing:
        issues.extend(f"MISSING_FIELD:{key}" for key in missing)
    if not isinstance(quote.get("source_id"), str) or not quote.get("source_id", "").strip():
        issues.append("INVALID_SOURCE_ID")
    if _parse_aware_timestamp(quote.get("observed_at")) is None:
        issues.append("INVALID_OR_MISSING_TIMESTAMP")
    numeric: dict[str, float] = {}
    for key in ("bid", "ask", "last"):
        value = quote.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
            issues.append(f"INVALID_NUMERIC_FIELD:{key}")
        else:
            numeric[key] = float(value)
            if numeric[key] < 0:
                issues.append(f"NEGATIVE_VALUE:{key}")
    if "bid" in numeric and "ask" in numeric and numeric["bid"] > numeric["ask"]:
        issues.append("CROSSED_MARKET")
    return _result(
        "SPX_QUOTE_MONITOR", "PASS" if not issues else "BLOCKED", issues,
        source_id=quote.get("source_id") if isinstance(quote.get("source_id"), str) else None,
        observed_at=quote.get("observed_at"),
        quote_fields_present=sorted(k for k in ("bid", "ask", "last") if k in numeric),
    )


def spx_session_context(session: dict[str, Any]) -> dict[str, Any]:
    """Validate externally supplied session metadata; never infer market hours."""
    issues: list[str] = []
    allowed = {"PREMARKET", "REGULAR", "POSTMARKET", "CLOSED", "UNKNOWN"}
    label = session.get("session_label")
    if label not in allowed:
        issues.append("INVALID_SESSION_LABEL")
    if not isinstance(session.get("calendar_source"), str) or not session.get("calendar_source", "").strip():
        issues.append("MISSING_CALENDAR_SOURCE")
    if _parse_aware_timestamp(session.get("observed_at")) is None:
        issues.append("INVALID_OR_MISSING_TIMESTAMP")
    if session.get("calendar_verified") is not True:
        issues.append("CALENDAR_NOT_VERIFIED")
    return _result(
        "SPX_SESSION_CONTEXT", "PASS" if not issues else "BLOCKED", issues,
        session_label=label if label in allowed else "UNKNOWN",
        calendar_source=session.get("calendar_source"),
        observed_at=session.get("observed_at"),
    )


def spx_levels_observer(
    current_value: Any, levels: Iterable[dict[str, Any]]
) -> dict[str, Any]:
    """Report distances to supplied, evidenced SPX reference levels; no signals."""
    issues: list[str] = []
    if isinstance(current_value, bool) or not isinstance(current_value, (int, float)) or not isfinite(float(current_value)):
        return _result("SPX_LEVELS_OBSERVER", "BLOCKED", ["INVALID_CURRENT_VALUE"], levels=[])
    reported: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in levels:
        if not isinstance(item, dict):
            issues.append("INVALID_LEVEL_RECORD")
            continue
        level_id, source_id, evidence_id, value = (
            item.get("level_id"), item.get("source_id"), item.get("evidence_id"), item.get("value")
        )
        if not isinstance(level_id, str) or not level_id.strip() or level_id in seen:
            issues.append("MISSING_OR_DUPLICATE_LEVEL_ID")
            continue
        seen.add(level_id)
        if not isinstance(source_id, str) or not source_id.strip() or not evidence_id:
            issues.append(f"UNPROVEN_LEVEL:{level_id}")
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
            issues.append(f"INVALID_LEVEL_VALUE:{level_id}")
            continue
        reported.append({
            "level_id": level_id,
            "value": float(value),
            "source_id": source_id,
            "distance_points": abs(float(current_value) - float(value)),
        })
    return _result(
        "SPX_LEVELS_OBSERVER", "PASS" if not issues else "BLOCKED", issues,
        current_value=float(current_value), levels=reported,
    )
