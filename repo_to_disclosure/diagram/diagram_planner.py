"""Build patent/paper-style figure plans from local scan evidence."""

from __future__ import annotations

import re

from repo_to_disclosure.diagram.models import DiagramEdge, DiagramNode, FigureSpec
from repo_to_disclosure.models import Candidate, ScanBundle
from repo_to_disclosure.security.redactor import redact_text
from repo_to_disclosure.text_repair import repair_mojibake


POINT_CLOUD_MARKERS = (
    "point cloud",
    "dynamic point",
    "gaussian",
    "entropy coding",
    "entropy",
    "variable bitrate",
    "lambda",
    "multi-scale",
    "temporal context",
    "lpips",
    "bpp",
)
ROBOT_MARKERS = ("robot", "tcp", "flange", "tool center", "法兰", "工具中心", "末端执行器")
REGISTRATION_MARKERS = (
    "steel ball",
    "metal ball",
    "fiducial",
    "landmark",
    "sphere",
    "金属球",
    "钢球",
    "标记点",
    "球心",
)


def _combined_text(scan: ScanBundle, candidates: list[Candidate]) -> str:
    parts = [scan.module]
    for candidate in candidates:
        parts.extend(
            [
                candidate.title_zh,
                candidate.title_en,
                candidate.technical_problem,
                candidate.technical_solution,
                candidate.technical_effect,
            ]
        )
    for ast_summary in scan.ast_summaries:
        parts.extend(ast_summary.algorithm_units)
    for file_summary in scan.files[:40]:
        parts.append(file_summary.path)
        parts.append(file_summary.excerpt[:800])
    for experiment in scan.experiments:
        parts.append(experiment.path)
        parts.extend(metric.name for metric in experiment.metrics)
    return repair_mojibake(" ".join(parts)).lower()


def detect_diagram_domain(scan: ScanBundle, candidates: list[Candidate]) -> str:
    text = _combined_text(scan, candidates)
    registration_score = sum(1 for marker in REGISTRATION_MARKERS if marker.lower() in text)
    robot_score = sum(1 for marker in ROBOT_MARKERS if marker.lower() in text)
    point_cloud_score = sum(1 for marker in POINT_CLOUD_MARKERS if marker.lower() in text)
    if "tcp" in text or robot_score >= 3:
        return "robot_tcp"
    if "point cloud" in text or point_cloud_score >= 2:
        return "point_cloud"
    if registration_score >= 1 and any(marker in text for marker in ("registration", "配准", "点集", "point set", "ct/cbct")):
        return "registration"
    return "generic"


def _clean_label(label: str, redaction_level: str) -> str:
    cleaned = repair_mojibake(redact_text(label, level=redaction_level)).replace("\n", " ").strip()
    # 技术交底书阶段不主动使用专利代理制图中的部件编号。
    # 代理机构后续可按权利要求和附图规则自行添加部件编号。
    cleaned = re.sub(r"^\s*\d{2,4}\s+", "", cleaned)
    return cleaned.strip()


def _safe_source_files(scan: ScanBundle, redaction_level: str) -> list[str]:
    selected: list[str] = []
    for file_summary in scan.files:
        if file_summary.purpose not in {"documentation", "source_code", "experiment_log"}:
            continue
        if file_summary.path.lower().startswith("readme"):
            path = "README.md"
        elif file_summary.purpose == "source_code":
            path = "target_module"
        elif file_summary.purpose == "experiment_log":
            path = "experiment_log"
        else:
            path = redact_text(file_summary.path.split("/")[-1], level=redaction_level)
        if path not in selected:
            selected.append(path)
        if len(selected) >= 6:
            break
    return selected


def _nodes(items: list[tuple[str, str]], redaction_level: str) -> list[DiagramNode]:
    return [DiagramNode(node_id, _clean_label(label, redaction_level)) for node_id, label in items]


def _edges(items: list[tuple[str, str] | tuple[str, str, str]]) -> list[DiagramEdge]:
    edges: list[DiagramEdge] = []
    for item in items:
        if len(item) == 2:
            source, target = item
            label = ""
        else:
            source, target, label = item
        edges.append(DiagramEdge(source, target, label))
    return edges


def _spec(
    scan: ScanBundle,
    *,
    figure_id: str,
    title_zh: str,
    figure_type: str,
    filename_stem: str,
    caption_zh: str,
    node_items: list[tuple[str, str]],
    edge_items: list[tuple[str, str] | tuple[str, str, str]],
    style: str,
    redaction_level: str,
    insert_after_section: str,
    sensitivity: str = "low",
) -> FigureSpec:
    return FigureSpec(
        figure_id=figure_id,
        title_zh=_clean_label(title_zh, redaction_level),
        figure_type=figure_type,
        filename_stem=filename_stem,
        caption_zh=_clean_label(caption_zh, redaction_level),
        nodes=_nodes(node_items, redaction_level),
        edges=_edges(edge_items),
        style=style,
        source_files=_safe_source_files(scan, redaction_level),
        source_evidence=["README summary", "AST units", "candidate technical solution"],
        sensitivity=sensitivity,
        redaction_level=redaction_level,
        insert_after_section=insert_after_section,
        notes_zh="该图仅展示高层模块关系，不包含源码、路径或未公开实验数值。",
    )


def _system_architecture(scan: ScanBundle, domain: str, style: str, redaction_level: str) -> FigureSpec:
    if domain == "point_cloud":
        patent_nodes = [
            ("N100", "点云/渲染特征输入模块"),
            ("N200", "多尺度特征准备模块"),
            ("N300", "时序上下文融合模块"),
            ("N400", "熵概率估计模块"),
            ("N500", "码流输出与渲染重建模块"),
        ]
        paper_nodes = [
            ("N100", "Point / rendering features"),
            ("N200", "Multi-scale preparation"),
            ("N300", "Temporal context fusion"),
            ("N400", "Entropy probability model"),
            ("N500", "Bitstream and rendering output"),
        ]
        caption = "图1为本发明实施例提供的系统整体架构示意图。"
    elif domain == "registration":
        patent_nodes = [
            ("N100", "CT/CBCT影像与标准点集输入模块"),
            ("N200", "标记球候选区域提取模块"),
            ("N300", "球心拟合与点集匹配模块"),
            ("N400", "刚体配准矩阵求解模块"),
            ("N500", "导航输出与误差评估模块"),
        ]
        paper_nodes = [
            ("N100", "Image and reference points"),
            ("N200", "Fiducial candidate extraction"),
            ("N300", "Sphere fitting and matching"),
            ("N400", "Rigid registration"),
            ("N500", "Navigation output and QC"),
        ]
        caption = "图1为本发明实施例提供的标记球影像配准系统整体架构示意图。"
    elif domain == "robot_tcp":
        patent_nodes = [
            ("N100", "机器人与导航位姿读取模块"),
            ("N200", "坐标系变换链构建模块"),
            ("N300", "TCP变换矩阵计算模块"),
            ("N400", "机器人控制器写入模块"),
            ("N500", "标定误差验证模块"),
        ]
        paper_nodes = [
            ("N100", "Robot and navigation pose input"),
            ("N200", "Transform-chain construction"),
            ("N300", "TCP transform solving"),
            ("N400", "Controller update"),
            ("N500", "Calibration validation"),
        ]
        caption = "图1为本发明实施例提供的机器人TCP标定系统整体架构示意图。"
    else:
        patent_nodes = [
            ("N100", "输入数据获取模块"),
            ("N200", "特征预处理模块"),
            ("N300", "核心算法处理模块"),
            ("N400", "输出生成模块"),
            ("N500", "技术效果评估模块"),
        ]
        paper_nodes = [
            ("N100", "Input acquisition"),
            ("N200", "Pre-processing"),
            ("N300", "Core algorithm"),
            ("N400", "Output generation"),
            ("N500", "Effect evaluation"),
        ]
        caption = "图1为本发明实施例提供的系统整体架构示意图。"
    return _spec(
        scan,
        figure_id="fig1",
        title_zh="系统整体架构示意图",
        figure_type="system_architecture",
        filename_stem="fig1_system_architecture",
        caption_zh=caption,
        node_items=patent_nodes if style == "patent" else paper_nodes,
        edge_items=[("N100", "N200"), ("N200", "N300"), ("N300", "N400"), ("N400", "N500")],
        style=style,
        redaction_level=redaction_level,
        insert_after_section="## 6. 技术方案",
    )


def _algorithm_flow(scan: ScanBundle, domain: str, style: str, redaction_level: str) -> FigureSpec:
    if domain == "point_cloud":
        nodes = [
            ("A", "输入点云或渲染特征"),
            ("B", "多尺度特征构建"),
            ("C", "跨帧时序上下文读取"),
            ("D", "λ 条件码率控制"),
            ("E", "符号概率分布估计"),
            ("F", "熵编码或熵解码"),
            ("G", "高斯/渲染友好表示输出"),
            ("H", "码率、质量或实时性评估"),
        ]
        edges = [("A", "B"), ("B", "C"), ("C", "D"), ("D", "E"), ("E", "F"), ("F", "G"), ("G", "H")]
    elif domain == "registration":
        nodes = [
            ("A", "输入CT/CBCT影像与标准标记球点集"),
            ("B", "多级阈值搜索高密度候选区域"),
            ("C", "连通域筛选并拟合金属球球心"),
            ("D", "距离指纹筛选与点序匹配"),
            ("E", "landmark刚体配准求解变换矩阵"),
            ("F", "误差评估并输出导航配准结果"),
        ]
        edges = [("A", "B"), ("B", "C"), ("C", "D"), ("D", "E"), ("E", "F")]
    elif domain == "robot_tcp":
        nodes = [
            ("A", "读取机器人与导航位姿"),
            ("B", "建立多坐标系变换链"),
            ("C", "计算法兰到TCP变换"),
            ("D", "写入机器人控制器"),
            ("E", "执行标定误差验证"),
        ]
        edges = [("A", "B"), ("B", "C"), ("C", "D"), ("D", "E")]
    else:
        nodes = [("A", "输入数据"), ("B", "预处理"), ("C", "核心算法模块"), ("D", "输出结果"), ("E", "技术效果评估")]
        edges = [("A", "B"), ("B", "C"), ("C", "D"), ("D", "E")]
    return _spec(
        scan,
        figure_id="fig2",
        title_zh="算法处理流程示意图",
        figure_type="algorithm_flow",
        filename_stem="fig2_algorithm_flow",
        caption_zh="图2为本发明实施例提供的算法处理流程示意图。",
        node_items=nodes,
        edge_items=edges,
        style=style,
        redaction_level=redaction_level,
        insert_after_section="## 9. 具体实施方式",
        sensitivity="medium" if redaction_level == "low" else "low",
    )


def _core_module(scan: ScanBundle, domain: str, style: str, redaction_level: str) -> FigureSpec:
    if domain == "point_cloud":
        nodes = [
            ("M100", "多尺度上下文分支"),
            ("M200", "时序特征分支"),
            ("M300", "λ 条件控制分支"),
            ("M400", "概率估计头"),
            ("M500", "熵编码接口"),
            ("M600", "渲染特征输出接口"),
        ]
        edges = [("M100", "M300"), ("M200", "M300"), ("M300", "M400"), ("M400", "M500"), ("M500", "M600")]
    elif domain == "registration":
        nodes = [
            ("M100", "阈值搜索单元"),
            ("M200", "连通域筛选单元"),
            ("M300", "球面拟合单元"),
            ("M400", "距离指纹匹配单元"),
            ("M500", "刚体配准单元"),
            ("M600", "误差质控与输出单元"),
        ]
        edges = [("M100", "M200"), ("M200", "M300"), ("M300", "M400"), ("M400", "M500"), ("M500", "M600")]
    elif domain == "robot_tcp":
        nodes = [
            ("M100", "机器人位姿读取单元"),
            ("M200", "导航参考架读取单元"),
            ("M300", "齐次变换链计算单元"),
            ("M400", "TCP矩阵写入单元"),
            ("M500", "标定误差验证单元"),
        ]
        edges = [("M100", "M300"), ("M200", "M300"), ("M300", "M400"), ("M400", "M500")]
    else:
        nodes = [
            ("M100", "输入单元"),
            ("M200", "预处理单元"),
            ("M300", "核心计算单元"),
            ("M400", "质量控制单元"),
            ("M500", "输出单元"),
        ]
        edges = [("M100", "M200"), ("M200", "M300"), ("M300", "M400"), ("M400", "M500")]
    return _spec(
        scan,
        figure_id="fig3",
        title_zh="核心模块结构示意图",
        figure_type="core_module_structure",
        filename_stem="fig3_core_module_structure",
        caption_zh="图3为本发明实施例提供的核心模块结构示意图。",
        node_items=nodes,
        edge_items=edges,
        style=style,
        redaction_level=redaction_level,
        insert_after_section="## 9. 具体实施方式",
    )


def _data_flow(scan: ScanBundle, domain: str, style: str, redaction_level: str) -> FigureSpec | None:
    if domain not in {"point_cloud", "registration", "robot_tcp"} and not scan.experiments:
        return None
    if domain == "point_cloud":
        nodes = [
            ("D100", "动态点云序列/渲染特征"),
            ("D200", "量化多尺度特征"),
            ("D300", "概率模型与码流"),
            ("D400", "重建/渲染友好表示"),
            ("D500", "码率、质量、实时性趋势"),
        ]
    elif domain == "registration":
        nodes = [
            ("D100", "CT/CBCT影像与标准标记球点集"),
            ("D200", "候选金属球球心集合"),
            ("D300", "有序对应点集"),
            ("D400", "影像到外部参考架变换矩阵"),
            ("D500", "误差结果与导航显示"),
        ]
    elif domain == "robot_tcp":
        nodes = [
            ("D100", "机器人位姿与导航跟踪数据"),
            ("D200", "多坐标系变换链"),
            ("D300", "法兰到TCP变换矩阵"),
            ("D400", "控制器TCP参数"),
            ("D500", "标定验证误差"),
        ]
    else:
        nodes = [
            ("D100", "输入数据类型"),
            ("D200", "中间表示"),
            ("D300", "输出数据类型"),
            ("D400", "技术效果"),
        ]
    edges = [(nodes[index][0], nodes[index + 1][0]) for index in range(len(nodes) - 1)]
    return _spec(
        scan,
        figure_id="fig4",
        title_zh="输入输出数据流示意图",
        figure_type="data_flow",
        filename_stem="fig4_data_flow",
        caption_zh="图4为本发明实施例提供的输入输出数据流示意图。",
        node_items=nodes,
        edge_items=edges,
        style=style,
        redaction_level=redaction_level,
        insert_after_section="## 9. 具体实施方式",
        sensitivity="medium",
    )


def plan_figures(
    scan: ScanBundle,
    candidates: list[Candidate],
    *,
    style: str = "patent",
    redaction_level: str = "medium",
    include_data_flow: bool = True,
) -> list[FigureSpec]:
    domain = detect_diagram_domain(scan, candidates)
    specs = [
        _system_architecture(scan, domain, style, redaction_level),
        _algorithm_flow(scan, domain, style, redaction_level),
        _core_module(scan, domain, style, redaction_level),
    ]
    if include_data_flow:
        data_flow = _data_flow(scan, domain, style, redaction_level)
        if data_flow is not None:
            specs.append(data_flow)
    return specs
