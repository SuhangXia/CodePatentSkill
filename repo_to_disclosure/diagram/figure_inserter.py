"""Insert generated figure references, drawing prompts, and inline diagrams."""

from __future__ import annotations

from repo_to_disclosure.diagram.figure_caption_generator import render_figure_captions
from repo_to_disclosure.diagram.figure_prompt_generator import chinese_placement_note, english_drawing_prompt
from repo_to_disclosure.diagram.mermaid_renderer import render_mermaid
from repo_to_disclosure.diagram.models import FigureSpec
from repo_to_disclosure.text_repair import repair_mojibake


def _same_heading(line: str, heading: str) -> bool:
    return repair_mojibake(line.strip()) == heading


def _insert_after_heading(markdown: str, heading: str, text: str) -> str:
    lines = markdown.splitlines()
    for index, line in enumerate(lines):
        if not _same_heading(line, heading):
            continue
        insert_at = index + 1
        while insert_at < len(lines) and not lines[insert_at].strip():
            insert_at += 1
        nearby = repair_mojibake("\n".join(lines[index : min(len(lines), index + 16)]))
        if repair_mojibake(text.strip()) in nearby:
            return markdown
        lines[insert_at:insert_at] = ["", text.strip(), ""]
        return "\n".join(lines) + "\n"
    return markdown


def _replace_section(markdown: str, heading: str, replacement: str) -> str:
    lines = markdown.splitlines()
    for index, line in enumerate(lines):
        if not _same_heading(line, heading):
            continue
        end = len(lines)
        for cursor in range(index + 1, len(lines)):
            if repair_mojibake(lines[cursor]).startswith("## "):
                end = cursor
                break
        new_lines = lines[: index + 1] + ["", replacement.strip(), ""] + lines[end:]
        return "\n".join(new_lines) + "\n"
    return markdown


def _captions_without_title(specs: list[FigureSpec]) -> str:
    captions = repair_mojibake(render_figure_captions(specs))
    return captions.replace("# 附图说明\n\n", "").strip()


def render_embedded_figure_section(specs: list[FigureSpec]) -> str:
    """Render captions, image prompts, and editable Mermaid sources."""
    lines = [_captions_without_title(specs), "", "### 附图与绘图提示词"]
    for index, spec in enumerate(specs, start=1):
        lines.extend(
            [
                "",
                f"#### 图{index}：{repair_mojibake(spec.title_zh)}",
                "",
                f"**中文配图说明**：{chinese_placement_note(spec)}",
                "",
                "**English image-generation prompt**:",
                "",
                "```text",
                english_drawing_prompt(spec),
                "```",
                "",
                "**可编辑 Mermaid 源图**:",
                "",
                repair_mojibake(render_mermaid(spec, fenced=True)).strip(),
            ]
        )
    return "\n".join(lines).strip()


def insert_figure_references(markdown: str, specs: list[FigureSpec], *, redaction_level: str = "medium") -> str:
    if not specs:
        return markdown

    markdown = _insert_after_heading(markdown, "## 6. 技术方案", "本方案的系统整体架构可参见图1。")
    markdown = _insert_after_heading(markdown, "## 9. 具体实施方式", "算法处理流程可参见图2，核心模块结构可参见图3。")
    if any(spec.figure_type == "data_flow" for spec in specs):
        markdown = _insert_after_heading(markdown, "## 9. 具体实施方式", "输入输出数据流可参见图4。")

    markdown = _replace_section(markdown, "## 8. 附图说明", render_embedded_figure_section(specs))
    safety_note = (
        f"附图已按 {redaction_level} 脱敏等级生成，并已在 Markdown 草稿中内嵌中文配图说明、英文绘图 prompt 和可编辑 Mermaid 源图；"
        "默认仅展示功能模块和处理关系，不包含源码、内部路径或精确未公开指标。"
    )
    markdown = _insert_after_heading(markdown, "## 14. 保密与脱敏说明", safety_note)
    return repair_mojibake(markdown)
