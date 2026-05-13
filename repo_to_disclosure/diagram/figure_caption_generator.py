"""Generate Chinese technical-disclosure figure captions."""

from __future__ import annotations

from repo_to_disclosure.diagram.models import FigureSpec


def render_figure_captions(specs: list[FigureSpec]) -> str:
    lines = ["# 附图说明", ""]
    captions_by_type = {
        "system_architecture": "图1为本发明实施例提供的系统整体架构示意图。",
        "algorithm_flow": "图2为本发明实施例提供的算法处理流程示意图。",
        "core_module_structure": "图3为本发明实施例提供的核心模块结构示意图。",
        "data_flow": "图4为本发明实施例提供的输入输出数据流示意图。",
    }
    for spec in specs:
        lines.append(captions_by_type.get(spec.figure_type, spec.caption_zh) + "  ")
    lines.append("")
    return "\n".join(lines)
