"""Security report and redaction audit output."""

from __future__ import annotations

import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from repo_to_disclosure.io_utils import write_json, write_text
from repo_to_disclosure.models import SecretFinding, SecurityReport


def current_timestamp(fixed: str | None = None) -> str:
    if fixed:
        return fixed
    env_value = os.environ.get("CODEPATENTSKILL_FIXED_TIMESTAMP") or os.environ.get("REPO_TO_DISCLOSURE_FIXED_TIMESTAMP")
    if env_value:
        return env_value
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def render_secret_risk_report(report: SecurityReport) -> str:
    sections = [
        "# 保密风险报告",
        "",
        "本报告用于内部审查，不构成法律意见。外发给代理机构、外部评审或用于网页检索前，应由项目负责人复核。",
        "",
        f"推荐交底版本：**{report.recommended_disclosure_version}**",
        "",
    ]
    by_severity: dict[str, list[SecretFinding]] = {"high": [], "medium": [], "low": []}
    for finding in report.findings:
        by_severity.setdefault(finding.severity, []).append(finding)

    labels = {"high": "高风险项", "medium": "中风险项", "low": "低风险项"}
    for severity in ("high", "medium", "low"):
        sections.append(f"## {labels[severity]}")
        if not by_severity.get(severity):
            sections.append("- 未发现。")
        else:
            for finding in by_severity[severity]:
                line = f":{finding.line}" if finding.line else ""
                sections.append(
                    f"- `{finding.path}{line}` `{finding.category}` {finding.excerpt}；建议：{finding.recommendation_zh}"
                )
        sections.append("")

    sections.extend(
        [
            "## 不应直接外发或用于网页检索的内容",
            "- 原始源代码、长代码块、完整函数实现和未发布算法细节。",
            "- API key、访问令牌、邮箱、绝对路径、数据集路径、客户或合作方名称。",
            "- 未公开论文状态、匿名投稿信息、精确基准测试表格和消融实验日志。",
            "- 任何内部项目代号、保密标记或可反推出商业计划的信息。",
            "",
        ]
    )
    return "\n".join(sections)


def write_audit_log(
    output_dir: str | Path,
    mode: str,
    redaction_level: str,
    findings: list[SecretFinding],
    output_files: list[str],
    timestamp: str | None = None,
) -> Path:
    severity_counts = Counter(finding.severity for finding in findings)
    category_counts = Counter(finding.category for finding in findings)
    payload = {
        "timestamp": current_timestamp(timestamp),
        "mode": mode,
        "redaction_level": redaction_level,
        "counts_by_severity": dict(sorted(severity_counts.items())),
        "counts_by_category": dict(sorted(category_counts.items())),
        "output_files": sorted(output_files),
        "raw_secret_values_stored": False,
    }
    return write_json(Path(output_dir) / "redaction_log.json", payload)


def write_secret_risk_report(output_dir: str | Path, report: SecurityReport) -> Path:
    return write_text(Path(output_dir) / "secret_risk_report.md", render_secret_risk_report(report))
