"""Redaction policy levels."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RedactionPolicy:
    level: str
    redact_paths: bool
    redact_keys: bool
    redact_customers: bool
    redact_metrics: bool
    generalize_identifiers: bool


POLICIES = {
    "low": RedactionPolicy(
        level="low",
        redact_paths=False,
        redact_keys=True,
        redact_customers=False,
        redact_metrics=False,
        generalize_identifiers=False,
    ),
    "medium": RedactionPolicy(
        level="medium",
        redact_paths=True,
        redact_keys=True,
        redact_customers=True,
        redact_metrics=False,
        generalize_identifiers=False,
    ),
    "high": RedactionPolicy(
        level="high",
        redact_paths=True,
        redact_keys=True,
        redact_customers=True,
        redact_metrics=True,
        generalize_identifiers=True,
    ),
}


def get_policy(level: str) -> RedactionPolicy:
    try:
        return POLICIES[level]
    except KeyError as exc:
        raise ValueError(f"Unknown redaction level: {level}") from exc
