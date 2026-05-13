"""Safety checks for generated diagram sources and captions."""

from __future__ import annotations

import re

from repo_to_disclosure.diagram.models import DiagramSafetyFinding, DiagramSafetyReport, FigureSpec
from repo_to_disclosure.models import SecretFinding
from repo_to_disclosure.security.secret_detector import detect_text


LONG_IDENTIFIER_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]{28,}\b")


def _finding_from_secret(secret: SecretFinding, figure_id: str) -> DiagramSafetyFinding:
    return DiagramSafetyFinding(
        severity=secret.severity,
        category=secret.category,
        figure_id=figure_id,
        location=f"{secret.path}:{secret.line or ''}".rstrip(":"),
        excerpt=secret.excerpt,
        recommendation_zh=secret.recommendation_zh,
    )


def inspect_diagram_texts(
    items: dict[str, str],
    specs: list[FigureSpec],
    *,
    redaction_level: str = "medium",
) -> DiagramSafetyReport:
    findings: list[DiagramSafetyFinding] = []
    figure_by_path = {}
    for spec in specs:
        for suffix in (".mmd", ".svg", ".dot"):
            figure_by_path[f"figures/{spec.filename_stem}{suffix}"] = spec.figure_id
        figure_by_path["figure_captions.md"] = "captions"

    for location, text in items.items():
        figure_id = figure_by_path.get(location, "package")
        for secret in detect_text(text, location):
            if secret.category == "source_code_block" and (location.endswith(".mmd") or location == "figure_prompts.md"):
                continue
            findings.append(_finding_from_secret(secret, figure_id))
        if redaction_level == "high":
            for match in LONG_IDENTIFIER_RE.finditer(text):
                findings.append(
                    DiagramSafetyFinding(
                        severity="medium",
                        category="long_identifier",
                        figure_id=figure_id,
                        location=location,
                        excerpt=match.group(0)[:24] + "...",
                        recommendation_zh="高脱敏等级下应避免在附图中出现长实现标识符。",
                    )
                )

    conclusion = "REVIEW_NEEDED" if any(item.severity == "high" for item in findings) else "PASS"
    return DiagramSafetyReport(conclusion=conclusion, findings=findings)


def render_diagram_safety_report(report: DiagramSafetyReport) -> str:
    lines = ["# 附图安全检查报告", "", "## 总体结论", report.conclusion, ""]
    labels = {"high": "## 高风险项", "medium": "## 中风险项", "low": "## 低风险项"}
    for severity in ("high", "medium", "low"):
        lines.append(labels[severity])
        items = [finding for finding in report.findings if finding.severity == severity]
        if not items:
            lines.append("- 未发现。")
        else:
            for finding in items:
                lines.append(
                    f"- `{finding.figure_id}` `{finding.category}` `{finding.location}` {finding.excerpt}；建议：{finding.recommendation_zh}"
                )
        lines.append("")
    lines.extend(
        [
            "## 建议",
            "- 附图外发前应与 `secret_risk_report.md` 和 `prior_art_query_plan.md` 一并复核。",
            "- 如出现高风险项，应重新脱敏并重新生成附图；不得直接外发原始图源。",
            "",
        ]
    )
    return "\n".join(lines)
