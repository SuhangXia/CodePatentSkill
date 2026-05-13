"""Redaction helpers specialized for query planning."""

from __future__ import annotations

import re

from repo_to_disclosure.security.redactor import redact_text


NUMBER_RE = re.compile(r"(?<![A-Za-z])\b\d+(?:\.\d+)?%?\b")
PATH_LIKE_RE = re.compile(r"\b(?:src|lib|app|logs|outputs|tests|examples)/[A-Za-z0-9_./-]+\b")


def sanitize_query_text(text: str, level: str = "high") -> str:
    sanitized = redact_text(text, level=level)
    sanitized = PATH_LIKE_RE.sub("[REDACTED_PATH]", sanitized)
    sanitized = NUMBER_RE.sub("[REDACTED_METRIC]", sanitized)
    sanitized = " ".join(sanitized.split())
    return sanitized[:240]


def safe_query_terms(terms: list[str], level: str = "high") -> list[str]:
    cleaned: list[str] = []
    for term in terms:
        sanitized = sanitize_query_text(term, level=level)
        if sanitized and sanitized not in cleaned:
            cleaned.append(sanitized)
    return cleaned
