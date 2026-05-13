"""Sensitive information detection for local-first disclosure generation."""

from __future__ import annotations

import re
from collections import Counter

from repo_to_disclosure.models import FileSummary, SecretFinding, SecurityReport


API_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9_-]{10,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9_]{10,}\b"),
    re.compile(r"\bhf_[A-Za-z0-9_]{10,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._\-]{10,}\b", re.IGNORECASE),
]
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
WINDOWS_PATH_RE = re.compile(r"\b[A-Za-z]:\\[^\s,;\"'<>]+")
UNIX_PATH_RE = re.compile(r"(?<!\w)/(?:home|Users|datasets|mnt|data|private|var|tmp)/[^\s,;\"'<>]+")
DATASET_RE = re.compile(r"(?i)(/datasets/[^\s,;\"'<>]+|data/private[^\s,;\"'<>]*|internal_data[^\s,;\"'<>]*)")
INTERNAL_RE = re.compile(r"(?i)\b(confidential|internal|private|NDA|company confidential)\b")
CUSTOMER_RE = re.compile(r"(?i)\b(client|customer|vendor|partner)\b(?:\s*[:=]\s*|\s+)[A-Z][A-Za-z0-9_.&-]{2,}")
UNPUBLISHED_RE = re.compile(r"(?i)\b(submitted|under review|anonymous|rebuttal|camera ready)\b")
RISKY_FUNCTION_RE = re.compile(
    r"\b(?:def|class)\s+([A-Za-z_][A-Za-z0-9_]*(?:Secret|Internal|Private|Customer|Codename)[A-Za-z0-9_]*)"
)
UPPER_CODENAME_RE = re.compile(r"\b(?:PROJECT|CODENAME|INTERNAL)[-_ ]?([A-Z0-9]{4,})\b")
METRIC_HEADER_RE = re.compile(r"(?i)\b(PSNR|SSIM|MS-SSIM|LPIPS|BPP|FPS|latency|memory|accuracy|success_rate|MAE|AUC)\b")
METRIC_VALUE_RE = re.compile(r"(?i)\b(PSNR|SSIM|MS-SSIM|LPIPS|BPP|FPS|latency|memory|accuracy|success_rate|MAE|AUC)\b\s*[:=,|]\s*-?\d+(?:\.\d+)?")


def safe_excerpt(category: str, matched: str) -> str:
    if category == "api_key":
        return "[REDACTED_API_KEY]"
    if category == "absolute_path":
        return "[REDACTED_PATH]"
    if category == "dataset_path":
        return "[REDACTED_DATASET]"
    if category == "customer_name":
        return "[REDACTED_CUSTOMER]"
    if category == "benchmark_metric":
        return "[REDACTED_METRIC]"
    if category == "email":
        name, _, domain = matched.partition("@")
        return f"{name[:1]}***@{domain}"
    clean = " ".join(matched.split())
    if len(clean) <= 80:
        return clean
    return clean[:77] + "..."


def _finding(category: str, severity: str, path: str, line: int | None, matched: str, recommendation: str) -> SecretFinding:
    return SecretFinding(
        category=category,
        severity=severity,
        path=path,
        line=line,
        excerpt=safe_excerpt(category, matched),
        recommendation_zh=recommendation,
    )


def detect_text(text: str, path: str = "<memory>", purpose: str = "project_text") -> list[SecretFinding]:
    findings: list[SecretFinding] = []
    lines = text.splitlines()
    in_code_block = False
    code_block_start: int | None = None
    code_block_lines = 0

    if purpose == "experiment_log" and METRIC_HEADER_RE.search(text) and re.search(r"\d", text):
        findings.append(
            _finding(
                "benchmark_metric",
                "medium",
                path,
                1,
                "[experiment metric table]",
                "实验日志或消融实验表格中的精确未公开数值应默认脱敏。",
            )
        )

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            if in_code_block:
                if code_block_lines >= 12:
                    findings.append(
                        _finding(
                            "source_code_block",
                            "medium",
                            path,
                            code_block_start,
                            f"code block with {code_block_lines} lines",
                            "避免向外部材料发送长源代码块，可改写为流程步骤或伪代码。",
                        )
                    )
                in_code_block = False
                code_block_start = None
                code_block_lines = 0
            else:
                in_code_block = True
                code_block_start = lineno
                code_block_lines = 0
            continue
        if in_code_block:
            code_block_lines += 1

        for pattern in API_PATTERNS:
            for match in pattern.finditer(line):
                findings.append(
                    _finding("api_key", "high", path, lineno, match.group(0), "立即移除或轮换密钥，绝不用于外部检索或交底附件。")
                )
        for match in EMAIL_RE.finditer(line):
            findings.append(_finding("email", "low", path, lineno, match.group(0), "对外材料中应删除或泛化个人邮箱。"))
        for match in DATASET_RE.finditer(line):
            findings.append(
                _finding("dataset_path", "high", path, lineno, match.group(0), "数据集路径应替换为通用数据来源描述。")
            )
        for pattern in (WINDOWS_PATH_RE, UNIX_PATH_RE):
            for match in pattern.finditer(line):
                category = "dataset_path" if "dataset" in match.group(0).lower() else "absolute_path"
                severity = "high" if category == "dataset_path" else "medium"
                findings.append(
                    _finding(category, severity, path, lineno, match.group(0), "绝对路径应改写为相对角色描述或模块类型。")
                )
        for match in CUSTOMER_RE.finditer(line):
            findings.append(
                _finding("customer_name", "high", path, lineno, match.group(0), "客户、供应商或合作方名称需脱敏或经授权后再披露。")
            )
        for match in INTERNAL_RE.finditer(line):
            findings.append(
                _finding("internal_project", "medium", path, lineno, match.group(0), "内部代号和保密标记不应出现在外发查询或交底草稿中。")
            )
        for match in UNPUBLISHED_RE.finditer(line):
            findings.append(
                _finding("unpublished_paper", "medium", path, lineno, match.group(0), "未公开论文状态应删除或泛化，避免破坏保密或投稿匿名性。")
            )
        for match in RISKY_FUNCTION_RE.finditer(line):
            findings.append(
                _finding("sensitive_identifier", "medium", path, lineno, match.group(1), "带有内部含义的方法名应在外部材料中泛化。")
            )
        for match in UPPER_CODENAME_RE.finditer(line):
            findings.append(
                _finding("internal_project", "medium", path, lineno, match.group(0), "项目代号应替换为通用技术名称。")
            )
        if purpose == "experiment_log" or METRIC_VALUE_RE.search(line):
            if METRIC_HEADER_RE.search(line) and re.search(r"\d", line):
                findings.append(
                    _finding("benchmark_metric", "medium", path, lineno, line, "精确未公开实验数值应仅在内部委员会或律师保密协议场景下审慎披露。")
                )

    return findings


def detect_secrets(file_summaries: list[FileSummary]) -> list[SecretFinding]:
    findings: list[SecretFinding] = []
    for file_summary in file_summaries:
        findings.extend(detect_text(file_summary.excerpt, file_summary.path, file_summary.purpose))
    return sorted(findings, key=lambda item: (item.severity, item.path, item.line or 0, item.category))


def build_security_report(findings: list[SecretFinding]) -> SecurityReport:
    severity_counts = Counter(finding.severity for finding in findings)
    category_counts = Counter(finding.category for finding in findings)
    if severity_counts.get("high", 0):
        recommended = "conservative"
    elif severity_counts.get("medium", 0):
        recommended = "standard"
    else:
        recommended = "detailed"
    return SecurityReport(
        findings=findings,
        counts_by_severity=dict(sorted(severity_counts.items())),
        counts_by_category=dict(sorted(category_counts.items())),
        recommended_disclosure_version=recommended,
    )
