"""Questions for inventors and reviewers."""

from __future__ import annotations

from repo_to_disclosure.models import Candidate, SecurityReport


def generate_reviewer_questions(candidates: list[Candidate], security_report: SecurityReport) -> str:
    lines = [
        "# 发明人需要补充的问题",
        "",
        "以下问题用于内部补充，不构成法律意见。",
        "",
    ]
    for candidate in candidates:
        lines.extend(
            [
                f"## {candidate.id} {candidate.title_zh}",
                "- 该方案相对于最接近的已有实现，最核心的差异步骤是什么？",
                "- 哪些技术效果可以用已公开或可脱敏的数据支持？",
                "- 是否存在必须保留为商业秘密、不适合写入交底书的实现细节？",
                "- 是否已有论文投稿、客户交付、开源发布或公开演示计划？",
                "- 发明人、贡献比例、首次完成时间和关键实验记录是否可确认？",
                "",
            ]
        )
    if security_report.findings:
        lines.extend(
            [
                "## 保密复核",
                f"- 当前检测到 {len(security_report.findings)} 项潜在敏感信息，请逐项确认是否可进入交底材料。",
                "- 对外检索前，请优先使用 `prior_art_query_plan.md` 中的脱敏检索式。",
                "",
            ]
        )
    return "\n".join(lines)
