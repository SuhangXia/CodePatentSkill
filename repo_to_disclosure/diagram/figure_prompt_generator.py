"""Generate safe Chinese figure placement notes and English drawing prompts."""

from __future__ import annotations

from repo_to_disclosure.diagram.models import FigureSpec
from repo_to_disclosure.security.redactor import redact_text
from repo_to_disclosure.text_repair import repair_mojibake


TYPE_PURPOSE_ZH = {
    "system_architecture": "需要配一张系统整体架构图，重点展示输入、核心处理单元、输出和效果评估之间的关系。",
    "algorithm_flow": "需要配一张算法机理或处理流程示意图，不只是框图，应把关键数据、几何关系、匹配/估计过程和结果可视化出来。",
    "core_module_structure": "需要配一张核心模块结构图，展示算法内部功能单元、分支和接口之间的组织关系。",
    "data_flow": "需要配一张输入输出数据流或中间表示演化图，展示数据从输入到输出的变化过程。",
}


def _safe(value: str, level: str) -> str:
    return repair_mojibake(redact_text(value, level=level)).replace("\n", " ").strip()


def _all_label_text(spec: FigureSpec) -> str:
    parts = [spec.title_zh, spec.caption_zh, spec.figure_type]
    parts.extend(node.label for node in spec.nodes)
    parts.extend(edge.label for edge in spec.edges)
    return repair_mojibake(" ".join(parts)).lower()


def _prompt_domain(spec: FigureSpec) -> str:
    text = _all_label_text(spec)
    if any(token in text for token in ("金属球", "球心", "ct/cbct", "landmark", "刚体配准", "fiducial", "sphere")):
        return "metal_ball_registration"
    if any(token in text for token in ("点云", "point cloud", "gaussian", "rendering", "entropy", "bpp", "高斯")):
        return "point_cloud"
    if any(token in text for token in ("tcp", "法兰", "工具中心", "机器人", "flange")):
        return "robot_tcp"
    if any(token in text for token in ("配准", "registration", "点集", "坐标系")):
        return "generic_registration"
    return "generic"


def _labels(spec: FigureSpec) -> list[str]:
    return [_safe(node.label, spec.redaction_level) for node in spec.nodes]


def _edge_descriptions(spec: FigureSpec) -> list[str]:
    label_by_id = {node.id: _safe(node.label, spec.redaction_level) for node in spec.nodes}
    edges: list[str] = []
    for edge in spec.edges:
        source = label_by_id.get(edge.source, edge.source)
        target = label_by_id.get(edge.target, edge.target)
        if edge.label:
            edges.append(f"{source} -> {target} with arrow label '{_safe(edge.label, spec.redaction_level)}'")
        else:
            edges.append(f"{source} -> {target}")
    return edges


def _visual_note_zh(spec: FigureSpec) -> str:
    domain = _prompt_domain(spec)
    if spec.figure_type == "algorithm_flow" and domain == "metal_ball_registration":
        return (
            "建议画成科研论文风格的算法可视化：左侧为 CT/CBCT 体数据中的高亮金属球，中间依次展示阈值分割候选区域、"
            "连通域筛选、球面拟合得到球心、距离指纹匹配对应点，右侧展示刚体配准后的坐标系叠合与误差残差箭头。"
        )
    if spec.figure_type == "algorithm_flow" and domain in {"generic_registration", "point_cloud"}:
        return (
            "建议画成配准算法示意图：展示源点集/目标点集、关键点或特征、对应关系连线、变换矩阵作用前后、"
            "配准后的重叠结果和少量残差箭头，体现算法机理而不是普通流程框。"
        )
    if spec.figure_type == "algorithm_flow" and domain == "robot_tcp":
        return (
            "建议画成机器人标定机理示意图：展示机器人基座、法兰、末端工具、参考架和 TCP 点，"
            "用坐标系箭头和变换链说明 TCP 求解过程。"
        )
    if spec.figure_type == "algorithm_flow":
        return "建议画成科研绘图风格的算法示意图，用数据示例、小型坐标系、关键中间结果和处理箭头说明算法原理。"
    if spec.figure_type == "data_flow" and domain == "point_cloud":
        return "建议画出动态点云/渲染特征到多尺度特征、概率模型、码流和重建表示的演化过程，可包含小型点云帧示意。"
    if spec.figure_type == "data_flow" and domain == "metal_ball_registration":
        return "建议画出影像体数据、候选球心集合、有序对应点集、配准变换矩阵和导航显示结果之间的数据演化。"
    if spec.figure_type == "core_module_structure":
        return "建议画成清晰模块结构图，可采用分组框或泳道结构，但避免展示源码级函数名。"
    return "建议画成简洁的技术交底书示意图，使用描述性模块名称和清晰箭头，不添加代理机构制图编号。"


def chinese_placement_note(spec: FigureSpec) -> str:
    """Return a concise Chinese instruction for the figure placeholder."""
    purpose = TYPE_PURPOSE_ZH.get(spec.figure_type, "需要配一张技术方案示意图，展示本实施例的关键模块和处理关系。")
    labels = "、".join(_labels(spec)[:8])
    visual_note = _visual_note_zh(spec)
    return (
        f"{purpose}图中建议包含：{labels}。{visual_note}"
        "整体应为可编辑、清晰、适合技术交底书和科研审稿的示意图，不放源码、内部路径或未公开精确指标。"
    )


def _visual_form_en(spec: FigureSpec) -> str:
    domain = _prompt_domain(spec)
    if spec.figure_type == "system_architecture":
        return (
            "Create a clean technical system architecture diagram with descriptive rectangular modules, "
            "clear arrows, and a left-to-right or top-to-bottom structure. Do not use patent part-number labels."
        )
    if spec.figure_type == "algorithm_flow" and domain == "metal_ball_registration":
        return (
            "Create a scientific algorithm visualization, not just a block diagram. Use a multi-panel layout: "
            "(A) CT/CBCT volume slice with several bright spherical fiducial markers, "
            "(B) thresholded candidate regions, (C) connected-component filtering and sphere fitting with estimated centers, "
            "(D) distance-fingerprint matching between detected centers and a reference point set, "
            "(E) rigid landmark registration with coordinate frames, and (F) after-registration overlay with residual arrows."
        )
    if spec.figure_type == "algorithm_flow" and domain in {"generic_registration", "point_cloud"}:
        return (
            "Create a research-style registration visualization. Show source and target point sets, feature/keypoint matching lines, "
            "a transformation matrix arrow, before-and-after alignment panels, and small residual vectors after registration."
        )
    if spec.figure_type == "algorithm_flow" and domain == "robot_tcp":
        return (
            "Create a robotic calibration schematic. Show a robot base, flange frame, end-effector tool, reference marker frame, "
            "tool center point, coordinate axes, and a transformation-chain arrow explaining TCP solving."
        )
    if spec.figure_type == "algorithm_flow":
        return (
            "Create a clean scientific algorithm schematic with example data icons, intermediate representations, "
            "coordinate frames where useful, and step arrows that explain the mechanism."
        )
    if spec.figure_type == "data_flow" and domain == "point_cloud":
        return (
            "Create a data-evolution visualization: dynamic point cloud or rendering features on the left, multi-scale features, "
            "probability/bitstream representation, and reconstruction/rendering-friendly output on the right."
        )
    if spec.figure_type == "data_flow" and domain == "metal_ball_registration":
        return (
            "Create a data-flow visualization from CT/CBCT image data and reference metal-ball points to detected centers, "
            "ordered point correspondences, rigid transformation matrix, and navigation display output."
        )
    if spec.figure_type == "core_module_structure":
        return "Create a clean module-structure diagram with grouped functional units and concise arrows."
    return "Create a clean technical schematic suitable for a patent disclosure and internal technical review."


def _style_instruction(spec: FigureSpec) -> str:
    if spec.figure_type == "system_architecture" or spec.style == "patent":
        return (
            "Use a clean black-and-white technical disclosure style with simple boxes, arrows, axes, and callouts. "
            "Do not add patent part-number labels; those are added later by patent counsel if needed. "
            "For algorithm visualization panels, light grayscale shading is allowed to distinguish image/point-set examples."
        )
    return (
        "Use a clean top-tier paper style: white background, aligned panels, thin lines, restrained blue/gray accents, "
        "no decorative gradients, and no photorealistic rendering."
    )


def english_drawing_prompt(spec: FigureSpec) -> str:
    """Return a detailed English prompt that can be copied into an image model."""
    labels = _labels(spec)
    edges = _edge_descriptions(spec)
    prompt = f"""
Create an editable technical figure for a Chinese invention disclosure and technical review.
Figure title in Chinese: "{_safe(spec.title_zh, spec.redaction_level)}".
Recommended visual form: {_visual_form_en(spec)}
Visual style: {_style_instruction(spec)}
Use these Chinese labels as callouts, panel titles, module labels, or annotations as appropriate:
{chr(10).join(f"- {label}" for label in labels)}
Preserve the following logical order or relationships:
{chr(10).join(f"- {edge}" for edge in edges)}
Do not add patent part-number labels. Use descriptive technical labels only.
For algorithm visualizations, prefer concrete scientific elements such as image slices, point sets, fitted spheres, coordinate axes, correspondence lines, transformation arrows, before/after alignment panels, and residual-error arrows when they match the technical topic.
The figure must not be a marketing graphic and must not be a random decorative AI image.
Do not include source code, file paths, dataset locations, access credentials, third-party identities, company logos, undisclosed codenames, exact benchmark values, unpublished experimental numbers, or patent part-number labels.
Do not add extra proprietary modules beyond the labels above unless needed only for visual clarity.
Make the final image suitable for insertion into a Chinese technical disclosure document; keep it editable and easy for an engineer or patent attorney to redraw later.
""".strip()
    return repair_mojibake(prompt)


def render_single_figure_prompt(spec: FigureSpec) -> str:
    return "\n".join(
        [
            f"## {spec.figure_id} {repair_mojibake(spec.title_zh)}",
            "",
            f"**中文配图说明**：{chinese_placement_note(spec)}",
            "",
            "**English image-generation prompt**:",
            "",
            "```text",
            english_drawing_prompt(spec),
            "```",
            "",
        ]
    )


def render_figure_prompts(specs: list[FigureSpec]) -> str:
    lines = ["# 附图绘制提示词", ""]
    for spec in specs:
        lines.append(render_single_figure_prompt(spec).strip())
        lines.append("")
    return "\n".join(lines).strip() + "\n"
