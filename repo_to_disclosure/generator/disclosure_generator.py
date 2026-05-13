"""Chinese invention disclosure draft generation."""

from __future__ import annotations

from repo_to_disclosure.generator.formula_generator import render_formula_section
from repo_to_disclosure.generator.mermaid_generator import generate_mermaid_flowchart
from repo_to_disclosure.generator.reviewer_questions import generate_reviewer_questions
from repo_to_disclosure.invention.novelty_scorer import score_candidates
from repo_to_disclosure.models import Candidate, GenerationResult, ScanBundle, SecurityReport
from repo_to_disclosure.security.redactor import redact_text
from repo_to_disclosure.text_repair import repair_mojibake


VERSION_NOTES = {
    "conservative": "保守版：仅保留高层技术流程和效果，不包含精确路径、源码、未公开指标或敏感模块名。",
    "standard": "标准版：描述算法流程、输入输出和模块关系，但不包含原始源码和敏感数值。",
    "detailed": "详细版：可包含伪代码式步骤和泛化实验结果，仍避免原始源码和未经确认的商业秘密。",
}


def _cover_fields(candidate: Candidate) -> str:
    title = repair_mojibake(candidate.title_zh)
    return f"""## 基本信息（请填写）

**发明名称**：{title}

**发明人（按顺序填写）**：小明、小王、____________________________

**所属单位/部门**：____________________________

**联系人**：____________________________

**联系方式**：____________________________

**联系电话**：____________________________

**电子邮箱**：____________________________

**内部项目编号**：____________________________

**提交日期**：________年____月____日

**是否已公开/投稿/演示**：□ 否　□ 是，说明：____________________________
"""


def _is_tcp_candidate(candidate: Candidate) -> bool:
    text = f"{candidate.title_zh} {candidate.title_en} {candidate.technical_solution}".lower()
    return any(token in text for token in ("tcp", "tool center", "工具中心点", "法兰", "flange"))


def _is_fiducial_registration_candidate(candidate: Candidate) -> bool:
    text = f"{candidate.title_zh} {candidate.title_en} {candidate.technical_problem} {candidate.technical_solution}".lower()
    return any(
        token in text
        for token in (
            "steel ball",
            "metal ball",
            "fiducial",
            "marker",
            "image registration",
            "landmark",
            "金属球",
            "钢球",
            "标记物",
            "影像配准",
            "图像配准",
            "点集配准",
        )
    )


def _effective_redaction(version: str, requested: str) -> str:
    if version == "conservative":
        return "high"
    if version == "standard" and requested == "low":
        return "medium"
    return requested


def _safe_paths(candidate: Candidate, version: str) -> str:
    if not candidate.evidence_paths:
        return "本地项目材料。"
    if version == "conservative":
        return "本地源码模块、项目文档和实验摘要。"
    return "、".join(candidate.evidence_paths[:8])


def _technical_field(candidate: Candidate) -> str:
    if _is_fiducial_registration_candidate(candidate):
        return (
            "本技术涉及医学影像导航、光学定位、标记球识别、点集刚体配准及多坐标系空间配准领域，"
            "尤其涉及一种利用 CT/CBCT 影像中标记球与标准标记球点集求解影像坐标系到外部参考架坐标系变换的方法。"
        )
    if _is_tcp_candidate(candidate):
        return "本技术涉及医疗机器人、手术导航、光学定位、机器人末端工具标定以及多坐标系空间配准领域，尤其涉及一种将机器人法兰坐标系、末端参考架坐标系、光学定位坐标系和工具中心点坐标系统一的 TCP 标定方法。"
    return "本技术涉及计算机软件、人工智能算法、本地数据处理与工程化技术交底生成领域。"


def _background(candidate: Candidate) -> str:
    if _is_fiducial_registration_candidate(candidate):
        return (
            "医学影像导航系统通常需要在术前或术中 CT/CBCT 影像中规划目标区域和器械路径，并在术中通过光学定位系统跟踪外部参考架、探针或介入工具。"
            "为了使影像中的目标、血管、骨性结构和器械路径能够与真实空间对应，需要将影像坐标系与外部参考架坐标系统一。"
            "一种常见方式是在患者体表或标定夹具上布置多个金属球标记物，使其在影像中呈现高密度区域，同时在导航系统或测量设备中具有标准三维点集。"
            "现有人工点选或单阈值提取方式对金属伪影、噪声、骨性高密度结构和点序错误较敏感，容易造成配准结果不稳定。"
        )
    if _is_tcp_candidate(candidate):
        return (
            "在医疗机器人或手术机器人系统中，机器人控制器通常以法兰或默认工具坐标系作为运动控制基准，"
            "而真实执行手术动作的是安装在末端的导针、钻头、套筒或其他穿刺工具。由于工具装夹长度、"
            "参考架安装位置、工具模型偏移以及重复拆装误差的影响，机器人法兰坐标系与真实工具尖端之间存在空间偏移。"
            "若 TCP 未被准确标定，规划路径、导航显示位置和实际工具尖端位置之间会出现不一致。"
        )
    return "工程项目中的源码、设计文档和实验记录通常分散保存，直接用于交底时容易暴露源码、路径、客户信息、未公开指标或内部代号。需要一种本地优先的处理方式，将材料转换为结构化技术说明。"


def _purpose(candidate: Candidate) -> str:
    if _is_fiducial_registration_candidate(candidate):
        return (
            "本技术旨在提供一种面向医学影像导航系统的标记球影像配准方法，"
            "通过阈值搜索、连通域筛选、球面最小二乘拟合、距离指纹匹配和刚体 landmark 配准，"
            "自动获得影像标记球球心与标准标记球点集之间的对应关系及影像到外部参考架的变换矩阵，"
            "从而提高医学导航中影像空间、目标对象空间和光学定位空间的一致性。"
        )
    if _is_tcp_candidate(candidate):
        return (
            "本技术旨在提供一种面向医疗机器人的 TCP 标定方法，使系统能够基于机器人注册结果、光学定位结果和工具末端偏移信息，"
            "自动计算法兰坐标系到真实工具中心点的变换矩阵，并将该矩阵设置为机器人 TCP，从而提高机器人控制坐标链与手术导航坐标链的一致性。"
        )
    return "在不泄露核心源代码和敏感商业信息的前提下，帮助工程团队形成可复核的中文技术交底书草稿，并明确需要发明人补充的问题和保密风险。"


def _figure_description(candidate: Candidate) -> str:
    if _is_fiducial_registration_candidate(candidate):
        return (
            "建议附图包括：医学影像导航标记球配准系统组成图；CT/CBCT 影像中标记球候选区域提取流程图；"
            "球面拟合求取球心示意图；基于距离指纹的金属球筛选与编号匹配示意图；"
            "影像标记球点集到标准点集的刚体配准坐标系关系图；探针或介入器械由相机坐标系映射到影像坐标系的链式变换图。"
        )
    if _is_tcp_candidate(candidate):
        return (
            "建议附图包括：医疗机器人 TCP 标定系统组成示意图；基于末端参考架与工具偏移的 TCP 标定流程图；"
            "基于探针尖端反算的 TCP 标定流程图；相机坐标系、基座参考架坐标系、机器人基座坐标系、法兰坐标系和 TCP 坐标系之间的变换关系图。"
        )
    return "建议附图包括：本地材料扫描流程图、候选发明点抽取流程图、敏感信息检测与脱敏流程图、交底书生成流程图。"


def _implementation_text(candidate: Candidate, version: str) -> str:
    if _is_fiducial_registration_candidate(candidate):
        return (
            f"{VERSION_NOTES[version]}\n\n"
            "在一个实施例中，系统包括影像数据读取模块、金属球候选区域提取模块、球心拟合模块、几何指纹筛选模块、点集排序匹配模块、"
            "刚体配准模块、误差评价模块和导航矩阵输出模块。影像数据读取模块读取已裁剪或已定位到目标区域的 CT/CBCT 影像；"
            "候选区域提取模块根据影像最大灰度和最小灰度生成多个候选阈值，并对高灰度区域执行三维连通域分割；"
            "球心拟合模块对满足尺寸约束的连通域进行球面最小二乘拟合，获得候选金属球球心；"
            "几何指纹筛选模块计算标准标记球点集与候选球心点集的两两距离，利用邻域距离一致性去除误检点和重复点；"
            "点集排序匹配模块在存在编号歧义时通过排列搜索和配准误差评价选择最优点序；"
            "刚体配准模块调用 landmark 刚体配准得到影像坐标系到外部参考架坐标系的齐次变换矩阵；"
            "误差评价模块输出平均误差和最大误差，导航矩阵输出模块将配准矩阵写入相机/导航流程，供穿刺路径和探针显示使用。"
        )
    if _is_tcp_candidate(candidate):
        return (
            f"{VERSION_NOTES[version]}\n\n"
            "在一个实施例中，系统包括机器人控制模块、机器人注册模块、光学定位模块、工具显示模块和矩阵计算模块。"
            "机器人控制模块提供 TCP 复位和 TCP 写入接口；机器人注册模块输出基座参考架到机器人基座、法兰到末端参考架等变换关系；"
            "光学定位模块输出探针尖端、基座参考架和末端参考架的位姿；矩阵计算模块执行齐次矩阵级联、求逆和三维点变换。"
            "系统可先将 TCP 复位为法兰，再根据末端参考架到工具尖端偏移，或根据探针尖端反算结果，构造新的法兰到 TCP 变换并写入机器人。"
        )
    return (
        f"{VERSION_NOTES[version]}\n\n"
        "实施时，可先对目标仓库进行只读扫描，解析文档、Python 抽象语法树、C++/Qt 源码、实验日志和版本管理元数据；"
        "随后根据算法关键词、坐标变换关系、指标效果和文档描述抽取候选发明点；最后依据保密策略生成不同详细程度的交底草稿。"
    )


def _alternatives(candidate: Candidate) -> str:
    if _is_fiducial_registration_candidate(candidate):
        return (
            "可替代地，标记球可以设置于外部参考架、体表贴附夹具、介入模板或专用标定板上；影像来源可以是 CT、CBCT、锥形束 CT 或其他三维医学影像。"
            "候选区域筛选除面片数约束外，也可采用体素数、包围盒尺寸、拟合半径范围、球面残差或灰度统计约束。"
            "球心拟合可采用普通最小二乘、加权最小二乘、固定半径球拟合或鲁棒拟合；点集匹配可采用距离指纹、质心距离排序、排列搜索、RANSAC 或二者组合。"
            "刚体配准可由 VTK landmark transform、SVD/Kabsch 方法或等价的最小二乘刚体配准实现。"
        )
    if _is_tcp_candidate(candidate):
        return (
            "可替代地，末端工具可以是穿刺针、导针、骨钻、套筒、消融针或活检针；光学定位系统可以替换为电磁定位系统、"
            "机械臂内置测量系统或其他能够输出工具/参考架位姿的空间定位系统。工具末端偏移可以来自 CAD 模型、术前配置、"
            "多点探针采集、最小二乘拟合或球心拟合标定。系统还可在写入 TCP 后比较导航测量尖端与机器人计算尖端之间的偏差，"
            "若超过阈值则提示重新标定。"
        )
    return "可替代地，扫描范围可以限定为单个模块、多个源码目录或仅文档材料；候选发明点可按压缩、规划、渲染、预测、控制等不同技术主题拆分；脱敏级别可根据内部评审、律师保密协议或外部检索场景调整。"


def _protection_points(candidate: Candidate) -> str:
    if _is_fiducial_registration_candidate(candidate):
        return (
            "以下仅为非法律性质的撰写提示，不是正式权利要求：\n"
            "- 基于灰度阈值搜索、连通域分割和球面拟合自动提取 CT/CBCT 金属球球心的流程。\n"
            "- 基于标准标记球点集的两两距离指纹筛选候选影像球心并识别有效标记球的流程。\n"
            "- 在候选金属球编号存在歧义时，通过排列搜索和 landmark 配准误差选择最优点序的流程。\n"
            "- 基于影像标记球球心与标准标记球点集进行刚体配准，求解影像坐标系到外部参考架坐标系变换矩阵的方法。\n"
            "- 输出平均误差、最大误差并据此提示重新提取或复核点集的配准质量控制方法。\n"
            "- 将影像配准矩阵写入导航相机或医学导航链路，并用于探针、介入器械和规划路径在影像空间中显示的方法。"
        )
    if _is_tcp_candidate(candidate):
        return (
            "以下仅为非法律性质的撰写提示，不是正式权利要求：\n"
            "- 将机器人 TCP 先复位为法兰坐标系，再基于导航坐标链计算新 TCP 的流程。\n"
            "- 基于“法兰到末端参考架”与“末端参考架到工具尖端”的矩阵级联计算 TCP 的方法。\n"
            "- 基于光学探针尖端、相机到基座参考架、基座参考架到机器人基座以及机器人基座到法兰的变换链反算 TCP 的方法。\n"
            "- 将探针尖端点从相机坐标系转换到法兰坐标系，并据此构造法兰到 TCP 平移矩阵的方法。\n"
            "- 支持三点或四点采集并限制采集上限的 TCP 标定辅助流程。\n"
            "- 在医疗机器人中将 TCP 标定结果写入机器人控制器并用于术中导航与路径执行的方法。"
        )
    return (
        "以下仅为非法律性质的撰写提示，不是正式权利要求：\n"
        "- 围绕本地材料识别、候选技术方案抽取和敏感信息脱敏的组合流程。\n"
        "- 围绕目标算法单元的输入、处理步骤、输出和技术效果之间的关联关系。\n"
        "- 围绕不同披露版本生成交底草稿、风险报告和审查问题的本地工作流。"
    )


def _inventor_questions(candidate: Candidate) -> str:
    if _is_fiducial_registration_candidate(candidate):
        return (
            "- 标准标记球点集的来源是高精度测量、CAD 设计、光学采集还是人工录入？\n"
            "- 金属球数量、直径、空间排布是否有固定产品规格，是否需要在交底书中概括为范围？\n"
            "- 当前阈值搜索次数、连通域面片数上下限、距离容差和重复点阈值是否已有工程验证依据？\n"
            "- 影像配准误差的临床或工程通过阈值是多少，平均误差和最大误差分别如何判定？\n"
            "- 是否存在与呼吸、外部参考架松动或金属伪影相关的失败场景及重试策略？"
        )
    if _is_tcp_candidate(candidate):
        return (
            "- 当前产品中 TCP 标定主要用于哪类穿刺工具：导针、骨钻、套筒、活检针还是其他工具？\n"
            "- 三点/四点采集结果目前是否仅用于记录，还是已有多点拟合或误差评估逻辑？\n"
            "- 是否有标定后验证流程，例如比较机器人 TCP 与光学工具尖端之间的偏差？\n"
            "- TCP 标定的允许误差阈值是否已有内部标准？\n"
            "- 工具末端偏移量来自 CAD 模型、人工配置、光学标定还是其他来源？"
        )
    return (
        "- 最接近的现有技术或内部旧版本是什么？\n"
        "- 核心差异步骤是否已有可公开或可脱敏的实验支撑？\n"
        "- 哪些参数、数据、客户场景或实现细节必须保持商业秘密？\n"
        "- 是否已经投稿、开源、演示或对客户披露？"
    )


def _specific_steps(candidate: Candidate, version: str) -> list[str]:
    if _is_fiducial_registration_candidate(candidate):
        return [
            "S1：读取 CT/CBCT 影像及标准标记球点集，确认标准点集数量、空间排布和外部参考架信息。",
            "S2：统计影像灰度最大值和最小值，按照多级阈值搜索策略生成候选金属球提取阈值。",
            "S3：对阈值分割后的高密度区域执行三维连通域分割，并根据连通域面片数或体素数筛除过小噪声和过大伪影。",
            "S4：对每个候选连通域采样表面点，采用球面最小二乘拟合计算候选金属球球心和半径。",
            "S5：计算标准标记球点集与候选球心点集的两两距离指纹，依据邻域距离一致性迭代筛选有效球心并去除重复点。",
            "S6：在点集编号不确定时，对候选点序执行排列搜索，以平均 landmark 误差和最大 landmark 误差之和作为评价函数选择最优对应关系。",
            "S7：基于最优对应关系求解影像点集到标准点集/外部参考架点集的刚体变换矩阵，并记录为影像到外部参考架的配准矩阵。",
            "S8：输出平均误差、最大误差和配准状态；当误差超过阈值时提示重新提取金属球或复核标记物点集。",
            "S9：将通过质控的配准矩阵写入导航链路，使穿刺路径、探针或穿刺针能够在影像坐标系中实时显示。",
        ]
    if "TCP" in candidate.title_zh or "工具中心点" in candidate.title_zh or "医疗机器人" in candidate.title_zh:
        return [
            "S1：连接机器人与光学定位系统，读取机器人当前位姿、基座参考架位姿和末端参考架位姿。",
            "S2：将机器人当前 TCP 复位为法兰坐标系，避免历史 TCP 偏移参与新标定。",
            "S3：选择基于末端参考架与工具偏移的标定路径，或选择基于探针尖端反算的标定路径。",
            "S4：通过齐次矩阵级联、矩阵求逆和三维点变换，计算法兰坐标系下的 TCP 平移或位姿。",
            "S5：构造法兰到 TCP 的齐次变换矩阵，并调用机器人接口写入新的 TCP。",
            "S6：可选地采集多点数据或比较导航尖端与机器人 TCP 位置，计算标定验证误差。",
        ]
    if version == "conservative":
        return [
            "在本地读取项目材料并识别与目标技术相关的处理模块。",
            "抽象出输入、处理、输出和技术效果之间的关系。",
            "在脱敏后形成可供内部复核的技术交底草稿。",
        ]
    if version == "standard":
        return [
            "接收目标模块的输入数据或中间特征。",
            "通过算法单元完成特征变换、状态估计或核心计算。",
            "根据输出约束生成处理结果，并结合实验日志归纳技术效果。",
            "对路径、客户、数据集和精确指标执行脱敏。",
        ]
    return [
        "S1：获取输入数据、配置参数和目标处理约束。",
        "S2：调用候选算法单元进行特征编码、融合、估计或优化。",
        "S3：基于中间状态执行输出生成、质量控制或资源约束处理。",
        "S4：记录可复核的效果证据，并将敏感指标泛化为区间或趋势。",
        "S5：输出内部交底草稿、审查问题和保密风险说明。",
    ]


def _keywords(candidate: Candidate) -> str:
    if _is_fiducial_registration_candidate(candidate):
        return "医学影像配准；标记球；CT/CBCT；球面拟合；距离指纹；刚体配准；参考坐标系；导航定位；landmark 配准"
    if "TCP" in candidate.title_zh or "工具中心点" in candidate.title_zh or "医疗机器人" in candidate.title_zh:
        return "医疗机器人；工具中心点；TCP 标定；机器人法兰；光学定位；探针尖端；齐次变换矩阵；手术导航；末端执行器"
    words = [candidate.title_zh, "本地处理", "脱敏", "技术效果", "软件算法"]
    return "；".join(words)


def render_invention_points(candidates: list[Candidate], scan: ScanBundle) -> str:
    scores = score_candidates(candidates, scan)
    score_by_id = {score.candidate_id: score for score in scores}
    lines = ["# 候选发明点", ""]
    for candidate in candidates:
        score = score_by_id[candidate.id]
        lines.extend(
            [
                f"## {candidate.id} {candidate.title_zh}",
                f"- 技术问题：{candidate.technical_problem}",
                f"- 技术方案：{candidate.technical_solution}",
                f"- 技术效果：{candidate.technical_effect}",
                f"- 推荐披露级别：{candidate.recommended_disclosure_level}",
                f"- 置信度：{candidate.confidence:.2f}",
                f"- 新颖性信号：{score.novelty_signal}/5",
                f"- 技术效果信号：{score.technical_effect_signal}/5",
                f"- 保密风险：{score.secrecy_risk}/5",
                "",
            ]
        )
    return "\n".join(lines)


def build_source_trace_map(candidates: list[Candidate], scan: ScanBundle) -> dict[str, object]:
    return {
        "repo_root": scan.repo_root,
        "module": scan.module,
        "candidates": {
            candidate.id: {
                "title_zh": candidate.title_zh,
                "evidence_paths": candidate.evidence_paths,
                "sensitive_evidence": candidate.sensitive_evidence,
            }
            for candidate in candidates
        },
    }


def render_disclosure(
    scan: ScanBundle,
    candidates: list[Candidate],
    security_report: SecurityReport,
    version: str = "standard",
    redaction_level: str = "medium",
) -> str:
    candidate = candidates[0]
    steps = "\n".join(f"{index}. {step}" for index, step in enumerate(_specific_steps(candidate, version), start=1))
    formula_section = render_formula_section(scan, candidate)
    if formula_section:
        formula_section = "\n\n" + formula_section
    high_risk = security_report.counts_by_severity.get("high", 0)
    medium_risk = security_report.counts_by_severity.get("medium", 0)
    markdown = f"""# 技术交底书

{_cover_fields(candidate)}

## 1. 技术名称
{candidate.title_zh}

## 2. 技术领域
{_technical_field(candidate)}

## 3. 背景技术
{_background(candidate)}

## 4. 现有技术存在的问题
{candidate.technical_problem}

## 5. 发明目的
{_purpose(candidate)}

## 6. 技术方案
{candidate.technical_solution}

主要步骤如下：
{steps}
{formula_section}

证据来源：{_safe_paths(candidate, version)}

## 7. 有益效果
{candidate.technical_effect}

同时，该方案可降低人工整理交底材料的遗漏风险，提高内部知识产权评审效率，并通过脱敏策略降低外发检索或沟通中的泄密概率。

## 8. 附图说明
{_figure_description(candidate)}

## 9. 具体实施方式
{_implementation_text(candidate, version)}

## 10. 可替代实施例
{_alternatives(candidate)}

## 11. 建议保护点
{_protection_points(candidate)}

## 12. 关键词
{_keywords(candidate)}

## 13. 发明人需要补充的问题
{_inventor_questions(candidate)}

## 14. 保密与脱敏说明
本草稿不是法律意见，也不是正式专利申请文本。当前本地检测到高风险项 {high_risk} 个、中风险项 {medium_risk} 个。外发给代理机构、外部检索或其他第三方前，应复核保密风险报告和脱敏检索计划。
"""
    return repair_mojibake(redact_text(markdown, level=_effective_redaction(version, redaction_level)))


def generate_disclosure(
    scan: ScanBundle,
    candidates: list[Candidate],
    security_report: SecurityReport,
    version: str = "standard",
    redaction_level: str = "medium",
) -> GenerationResult:
    disclosure = render_disclosure(scan, candidates, security_report, version=version, redaction_level=redaction_level)
    invention_points = repair_mojibake(
        redact_text(render_invention_points(candidates, scan), level=_effective_redaction(version, redaction_level))
    )
    reviewer_questions = redact_text(
        generate_reviewer_questions(candidates, security_report),
        level=_effective_redaction(version, redaction_level),
    )
    reviewer_questions = repair_mojibake(reviewer_questions)
    mermaid = repair_mojibake(
        redact_text(generate_mermaid_flowchart(scan, candidates), level=_effective_redaction(version, redaction_level))
    )
    return GenerationResult(
        disclosure_markdown=disclosure,
        invention_points_markdown=invention_points,
        reviewer_questions_markdown=reviewer_questions,
        mermaid_markdown=mermaid,
        source_trace_map=build_source_trace_map(candidates, scan),
    )
