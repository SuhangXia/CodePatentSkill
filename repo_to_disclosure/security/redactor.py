"""Text redaction helpers for external-safe artifacts."""

from __future__ import annotations

import re
from collections import Counter

from repo_to_disclosure.security.policy import get_policy


API_PATTERNS = [
    (re.compile(r"\bsk-[A-Za-z0-9_-]{10,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bghp_[A-Za-z0-9_]{10,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bhf_[A-Za-z0-9_]{10,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bBearer\s+[A-Za-z0-9._\-]{10,}\b", re.IGNORECASE), "Bearer [REDACTED_API_KEY]"),
]
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
WINDOWS_PATH_RE = re.compile(r"\b[A-Za-z]:\\[^\s,;\"'<>]+")
UNIX_PATH_RE = re.compile(r"(?<!\w)/(?:home|Users|datasets|mnt|data|private|var|tmp)/[^\s,;\"'<>]+")
DATASET_RE = re.compile(r"(?i)(/datasets/[^\s,;\"'<>]+|data/private[^\s,;\"'<>]*|internal_data[^\s,;\"'<>]*)")
CUSTOMER_RE = re.compile(r"(?i)\b(client|customer|vendor|partner)\b(?:\s*[:=]\s*|\s+)[A-Z][A-Za-z0-9_.&-]{2,}")
METRIC_VALUE_RE = re.compile(
    r"(?i)\b(PSNR|SSIM|MS-SSIM|LPIPS|BPP|FPS|latency|memory|accuracy|success_rate|MAE|AUC)\b\s*[:=]\s*-?\d+(?:\.\d+)?%?"
)
SENSITIVE_IDENTIFIER_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*(?:Secret|Internal|Private|Customer|Codename)[A-Za-z0-9_]*\b")
MODULE_PATH_RE = re.compile(r"\b(?:src|lib|app|repo_to_disclosure)/[A-Za-z0-9_./-]+\b")


def _sub_count(pattern: re.Pattern[str], replacement: str, text: str) -> tuple[str, int]:
    return pattern.subn(replacement, text)


def redact_with_counts(text: str, level: str = "medium") -> tuple[str, dict[str, int]]:
    policy = get_policy(level)
    counts: Counter[str] = Counter()
    redacted = text

    if policy.redact_keys:
        for pattern, replacement in API_PATTERNS:
            redacted, count = _sub_count(pattern, replacement, redacted)
            counts["api_key"] += count
        redacted, count = _sub_count(EMAIL_RE, "[REDACTED_EMAIL]", redacted)
        counts["email"] += count

    if policy.redact_paths:
        for pattern, replacement, category in (
            (DATASET_RE, "[REDACTED_DATASET]", "dataset_path"),
            (WINDOWS_PATH_RE, "[REDACTED_PATH]", "absolute_path"),
            (UNIX_PATH_RE, "[REDACTED_PATH]", "absolute_path"),
        ):
            redacted, count = _sub_count(pattern, replacement, redacted)
            counts[category] += count

    if policy.redact_customers:
        redacted, count = _sub_count(CUSTOMER_RE, "[REDACTED_CUSTOMER]", redacted)
        counts["customer_name"] += count

    if policy.redact_metrics:
        redacted, count = _sub_count(METRIC_VALUE_RE, r"\1: [REDACTED_METRIC]", redacted)
        counts["benchmark_metric"] += count

    if policy.generalize_identifiers:
        for pattern, category in ((SENSITIVE_IDENTIFIER_RE, "sensitive_identifier"), (MODULE_PATH_RE, "module_path")):
            redacted, count = _sub_count(pattern, "[REDACTED_IDENTIFIER]", redacted)
            counts[category] += count

    return redacted, dict(sorted((key, value) for key, value in counts.items() if value))


def redact_text(text: str, level: str = "medium") -> str:
    redacted, _ = redact_with_counts(text, level=level)
    return redacted
