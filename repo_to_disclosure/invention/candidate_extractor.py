"""Heuristic invention candidate extraction without an external LLM."""

from __future__ import annotations

import re

from repo_to_disclosure.invention.tech_effect_mapper import map_experiments_to_effects
from repo_to_disclosure.models import Candidate, ScanBundle


CLAIM_HINTS = (
    "improve",
    "reduce",
    "lower",
    "faster",
    "efficient",
    "novel",
    "adaptive",
    "robust",
    "compress",
    "quality",
    "latency",
    "accuracy",
    "calibration",
    "calibrate",
    "tcp",
    "tool center",
    "flange",
    "probe",
    "drill",
    "robot",
    "needle",
    "puncture",
    "steel ball",
    "reference_marker_points",
    "image_marker_points",
    "metal ball",
    "fiducial",
    "marker",
    "image registration",
    "landmark",
    "fit_sphere",
    "vtkconnectivityfilter",
    "reference_to_image",
    "提升",
    "降低",
    "优化",
    "自适应",
    "鲁棒",
    "标定",
    "法兰",
    "探针",
    "钻头",
    "穿刺",
    "机器人",
    "末端",
)


FIDUCIAL_MARKER_HINTS = (
    "steel ball",
    "reference_marker_points",
    "image_marker_points",
    "metal ball",
    "fiducial",
    "marker",
    "bead",
    "image registration",
    "imageregistration",
    "landmark",
    "vtkconnectivityfilter",
    "vtklandmarktransform",
    "surface registration",
    "fit_sphere",
    "sortpointsetbasedongeometry",
    "reference_to_image",
    "ct marker",
    "金属球",
    "钢球",
    "标记物",
    "影像配准",
    "图像配准",
    "点集配准",
    "球心",
    "刚体配准",
)

DOMAIN_HINTS: dict[str, tuple[str, ...]] = {
    "respiration_phase": ("breath", "respiration", "phase", "monitor", "呼吸", "相位", "多点监测"),
    "pose_planning": ("optimal pose", "precompute", "pose", "planning", "trajectory", "collision", "最优位姿", "预计算", "规划"),
    "drr_mpr_projection": ("drr", "mpr", "projection", "ray", "xray", "slice", "投影", "切面", "二维", "x光"),
    "implant_hip": ("hip", "tha", "acetabulum", "cup", "implant", "femur", "髋臼", "髋关节", "假体", "股骨"),
    "hand_eye_calibration": ("handeye", "hand eye", "eye in hand", "camera calibration", "手眼标定", "眼在手上"),
    "navigation_tracking": ("navigation", "tracking", "reference frame", "optical", "ndi", "vega", "导航", "光学跟踪", "参考架"),
    "collision_detection": ("collision", "obstacle", "safety distance", "碰撞", "安全距离", "防碰撞"),
    "mixed_reality": ("mixed reality", "augmented reality", "hololens", "mr", "ar", "混合现实", "增强现实"),
    "image_registration": ("registration", "icp", "surface matching", "point set", "landmark", "配准", "点集", "表面匹配"),
}

DOMAIN_TITLES: dict[str, tuple[str, str]] = {
    "respiration_phase": ("一种基于多点监测的肺穿刺呼吸相位检测方法", "Respiratory phase detection method for lung puncture based on multi-point monitoring"),
    "pose_planning": ("一种医疗机器人导航中末端执行器最优位姿的预计算方法", "Precomputation method for optimal end-effector pose in medical robot navigation"),
    "drr_mpr_projection": ("一种基于三维医学影像的二维投影与切面显示优化方法", "Two-dimensional projection and slice display optimization based on 3D medical images"),
    "implant_hip": ("一种面向髋关节置换规划的假体配准与可视化方法", "Implant registration and visualization method for hip arthroplasty planning"),
    "hand_eye_calibration": ("一种手术机器人的手眼标定方法", "Hand-eye calibration method for a surgical robot"),
    "navigation_tracking": ("一种影像导航手术机器人系统及其跟踪方法", "Image-guided surgical robot system and tracking method"),
    "collision_detection": ("一种机械臂碰撞检测与安全约束方法", "Collision detection and safety-constraint method for a robotic arm"),
    "mixed_reality": ("一种结合增强现实与光学跟踪的手术导航配准方法", "Surgical navigation registration method combining augmented reality and optical tracking"),
    "image_registration": ("一种面向手术导航的医学影像空间配准方法", "Medical image spatial registration method for surgical navigation"),
}


def _text_claims(scan: ScanBundle) -> list[str]:
    claims: list[str] = []
    for file_summary in scan.files:
        if file_summary.purpose not in {"documentation", "source_code", "ui_definition"}:
            continue
        sentences = re.split(r"(?<=[.!?。！？])\s+", file_summary.excerpt)
        for sentence in sentences:
            lowered = sentence.lower()
            if any(hint in lowered for hint in CLAIM_HINTS):
                clean = " ".join(sentence.split())
                if clean:
                    claims.append(clean[:180])
    return claims[:8]


def _algorithm_units(scan: ScanBundle) -> list[str]:
    units: list[str] = []
    for summary in scan.ast_summaries:
        units.extend(summary.algorithm_units)
    return sorted(set(units))


def _evidence_paths(scan: ScanBundle) -> list[str]:
    paths = []
    for file_summary in scan.files:
        if file_summary.purpose in {"source_code", "documentation", "experiment_log", "ui_definition"}:
            paths.append(file_summary.path)
    return sorted(paths)[:12]


def _joined_scan_text(scan: ScanBundle, claims: list[str], units: list[str]) -> str:
    excerpts = " ".join(file_summary.excerpt for file_summary in scan.files[:80])
    return " ".join(units + claims + [excerpts]).lower()


def _has_tcp_signal(text: str) -> bool:
    return any(
        token in text
        for token in (
            "tcp",
            "tool center",
            "flange",
            "probe",
            "drill",
            "标定",
            "法兰",
            "探针",
            "钻头",
            "穿刺",
            "末端",
        )
    )


def _has_fiducial_registration_signal(text: str) -> bool:
    return any(token in text for token in FIDUCIAL_MARKER_HINTS) and not _has_tcp_signal(text)


def _domain_from_text(text: str) -> str:
    for domain, tokens in DOMAIN_HINTS.items():
        if any(token.lower() in text for token in tokens):
            return domain
    return ""


def _title_from_units(units: list[str], claims: list[str], scan: ScanBundle) -> tuple[str, str]:
    joined = _joined_scan_text(scan, claims, units)
    if _has_fiducial_registration_signal(joined):
        return "一种基于标记球的医学影像空间配准方法", "Fiducial sphere based medical image registration method"
    if _has_tcp_signal(joined):
        return "一种面向医疗机器人的工具中心点标定方法", "Tool center point calibration method for a medical robot"
    domain = _domain_from_text(joined)
    if domain in DOMAIN_TITLES:
        return DOMAIN_TITLES[domain]
    if any(token in joined for token in ("entropy", "compression", "bpp", "codec", "quantization")):
        return "一种面向压缩任务的自适应熵建模与码率优化方法", "Adaptive entropy modeling and bitrate optimization for compression"
    if any(token in joined for token in ("planner", "controller", "policy", "success_rate")):
        return "一种面向任务执行的自适应规划与控制方法", "Adaptive planning and control for task execution"
    if any(token in joined for token in ("attention", "transformer", "fusion", "encoder", "decoder")):
        return "一种基于特征融合的模型编码与解码处理方法", "Feature-fusion based model encoding and decoding method"
    if any(token in joined for token in ("rendering", "gaussian", "psnr", "ssim", "lpips")):
        return "一种面向重建质量优化的渲染处理方法", "Rendering method for reconstruction quality optimization"
    return "一种基于本地项目材料的软件技术处理方法", "Software technical processing method derived from local project materials"


def _solution_from_scan(scan: ScanBundle, units: list[str], claims: list[str]) -> str:
    joined = _joined_scan_text(scan, claims, units)
    if _has_fiducial_registration_signal(joined):
        return (
            "该方案在医学影像导航流程中，先从 CT/CBCT 影像中按灰度阈值搜索候选高密度区域，"
            "通过连通域分割、球面最小二乘拟合和几何距离指纹筛选获得影像标记球球心；"
            "再将影像球心与标准标记球点集进行自动编号匹配，并基于刚体 landmark 配准求解影像坐标系到外部参考架坐标系的齐次变换矩阵，"
            "最后输出平均误差、最大误差及可复用的影像配准矩阵，用于介入路径、探针或器械在影像空间中的实时显示与导航。"
        )
    if _has_tcp_signal(joined):
        return (
            "该方案在医疗机器人或手术机器人系统中，先将机器人末端工具坐标系复位到法兰坐标系，"
            "再结合光学定位系统获取探针尖端、机器人基座参考架、末端参考架和工具末端偏移等信息，"
            "通过多坐标系齐次变换链计算法兰到工具中心点的变换矩阵，并将该矩阵写入机器人 TCP。"
        )
    domain = _domain_from_text(joined)
    if domain == "respiration_phase":
        return (
            "该方案在呼吸运动导航过程中采集体表或器械相关的多个监测点位移序列，先对各监测点进行时间同步、去噪和基线校正，"
            "再融合多个点的周期性位移特征生成呼吸状态信号，并依据峰谷、相位角或门控窗口判断当前呼吸相位，"
            "从而为穿刺路径执行、影像显示或机器人运动提供相位约束。"
        )
    if domain == "pose_planning":
        return (
            "该方案围绕穿刺路径、患者影像空间、机器人可达空间和末端执行器几何约束，预先构建候选末端位姿集合，"
            "对每个候选位姿计算路径对准误差、姿态偏差、碰撞风险、关节可达性和视野/操作裕度等代价，"
            "并选择综合代价最小且满足安全约束的末端执行器位姿作为导航执行前的推荐位姿。"
        )
    if domain == "drr_mpr_projection":
        return (
            "该方案基于三维 CT 或规划数据体，建立体数据坐标系、投影平面坐标系和观察坐标系之间的变换关系，"
            "通过射线采样、体素插值、深度遮挡判断或切面重采样生成二维 DRR/MPR 显示结果，"
            "并对假体、器械或骨性结构进行叠加显示和可视化优化。"
        )
    if domain == "implant_hip":
        return (
            "该方案从髋关节 CT、重建骨模型和假体规划模型出发，对髋臼杯、股骨或相关骨性结构建立空间配准关系，"
            "计算假体与骨面之间的覆盖、贴合、碰撞、密度或规划参数，并以可视化方式辅助术前规划或术中导航复核。"
        )
    if domain == "hand_eye_calibration":
        return (
            "该方案采集机器人末端位姿与光学相机观测位姿之间的多组对应数据，建立机器人基座、末端、相机和标定工具坐标系，"
            "通过手眼标定方程求解相机与机器人末端或基座之间的固定变换，并利用残差评价标定结果。"
        )
    if domain == "navigation_tracking":
        return (
            "该方案将医学影像、光学跟踪相机、外部参考架、器械参考架和机器人运动模块统一到同一导航坐标链中，"
            "通过实时跟踪参考架位姿和链式坐标变换实现器械、路径或目标点在影像空间中的同步显示。"
        )
    if domain == "collision_detection":
        return (
            "该方案根据机器人连杆、末端器械、患者影像模型和安全区域构建碰撞检测对象，"
            "实时计算几何距离或包围体相交关系，并在风险超过阈值时触发限速、停止或重新规划。"
        )
    if domain == "mixed_reality":
        return (
            "该方案将增强现实显示设备、光学跟踪相机和医学影像导航坐标系进行空间配准，"
            "使规划路径、目标区域和器械姿态能够以虚实融合方式叠加到患者或模型空间中。"
        )
    if domain == "image_registration":
        return (
            "该方案从医学影像、点云、表面模型或标记点集中提取可配准特征，"
            "通过粗配准、刚体点集匹配、ICP 或 landmark 变换求解空间变换矩阵，并以重投影误差、点到点误差或表面距离评价配准质量。"
        )
    if units:
        listed = "、".join(units[:8])
        return (
            f"该方案围绕 {listed} 等算法单元组织处理流程，在本地完成输入解析、特征处理、"
            "核心计算和结果输出，并通过模块化步骤减少对人工规则或外部服务的依赖。"
        )
    source_paths = [item.path for item in scan.files if item.purpose == "source_code"]
    if source_paths:
        return "该方案基于目标源码模块抽取输入、处理和输出关系，形成可复用的软件处理流程。"
    return "该方案根据项目文档和配置材料归纳技术流程，形成可供工程复核的交底草案。"


def _problem_from_claims(scan: ScanBundle, claims: list[str], units: list[str]) -> str:
    joined = _joined_scan_text(scan, claims, units)
    if _has_fiducial_registration_signal(joined):
        return (
            "医学影像导航系统需要将术前或术中影像坐标系与外部参考架/光学定位坐标系统一。"
            "传统基于人工点选标记物或手动调整阈值的方式容易受到金属伪影、骨性高密度区域、球心提取误差和点集编号不一致的影响，"
            "导致影像配准矩阵不稳定，进而影响路径显示、探针可视化和导航精度。"
        )
    if _has_tcp_signal(joined):
        return (
            "医疗机器人或手术机器人在更换钻头、导针或末端执行器后，机器人法兰坐标系与真实工具尖端之间存在偏差，"
            "若未准确标定 TCP，将影响术中导航、路径跟踪和末端定位精度。"
        )
    domain = _domain_from_text(joined)
    if domain == "respiration_phase":
        return "肺穿刺过程中靶点随呼吸发生周期性位移，单点监测容易受局部噪声、贴附位置和患者运动影响，导致相位判断不稳定。"
    if domain == "pose_planning":
        return "医疗机器人末端位姿需要同时满足路径对准、可达性、避障、器械姿态和操作空间约束，人工逐项调试效率低且一致性不足。"
    if domain == "drr_mpr_projection":
        return "三维医学影像与二维 X 光、MPR 切面或假体显示之间存在投影关系复杂、遮挡判断困难和显示信息不直观的问题。"
    if domain == "implant_hip":
        return "髋关节置换规划中假体与骨面、骨密度和目标解剖结构之间的空间关系复杂，人工判断贴合率、覆盖率或碰撞风险效率较低。"
    if domain == "hand_eye_calibration":
        return "手术机器人、光学相机和末端工具之间存在固定但未知的空间变换，若标定不准，会造成导航显示与机器人运动不一致。"
    if domain == "navigation_tracking":
        return "影像导航系统涉及外部参考架、器械参考架、相机和机器人等多个坐标系，坐标链不一致会影响术中目标定位和器械显示。"
    if domain == "collision_detection":
        return "机器人运动过程中可能接近患者、器械、台车或环境障碍物，缺少实时安全约束会增加碰撞风险。"
    if domain == "mixed_reality":
        return "增强现实显示内容需要与患者、影像和光学跟踪空间准确对齐，配准误差会导致虚实叠加位置偏差。"
    if domain == "image_registration":
        return "医学影像、点云或模型之间的空间配准容易受初始位姿、噪声、局部表面缺失和标记点误差影响，导致变换矩阵不稳定。"
    if claims:
        return "现有实现可能存在效率、质量、码率、鲁棒性或工程复用方面的改进空间；项目材料中已有相关改进线索。"
    return "现有工程材料分散在源码、文档和实验记录中，难以直接形成结构化、可审阅的技术交底内容。"


def _effect_from_experiments(scan: ScanBundle, claims: list[str], units: list[str]) -> str:
    effects = map_experiments_to_effects(scan.experiments)
    if effects:
        return "；".join(effects[:5]) + "。"
    joined = _joined_scan_text(scan, claims, units)
    if _has_fiducial_registration_signal(joined):
        return (
            "有助于提高金属球标记物提取的自动化程度和抗干扰能力，减少人工点选与编号错误，"
            "并通过平均误差和最大误差反馈提升影像坐标系、外部参考架坐标系与导航坐标链的一致性。"
        )
    if _has_tcp_signal(joined):
        return (
            "有助于提高机器人末端工具尖端定位的一致性，降低手工输入 TCP 偏移带来的误差，"
            "并提升术中导航坐标链与机器人控制坐标链的一致性。"
        )
    domain = _domain_from_text(joined)
    if domain:
        return (
            "有助于提高多坐标系空间关系求解的自动化程度和一致性，减少人工交互造成的误差，"
            "并通过误差评价、阈值控制或可视化反馈提升术前规划、术中导航和结果复核的可靠性。"
        )
    return "有助于提升处理流程的一致性、可复用性和工程审阅效率。"


def extract_candidates(scan: ScanBundle) -> list[Candidate]:
    units = _algorithm_units(scan)
    claims = _text_claims(scan)
    title_zh, title_en = _title_from_units(units, claims, scan)
    evidence_paths = _evidence_paths(scan)
    experiment_paths = [experiment.path for experiment in scan.experiments]
    confidence = min(
        0.85,
        0.35
        + min(0.25, len(units) * 0.05)
        + min(0.15, len(claims) * 0.03)
        + min(0.15, len(scan.experiments) * 0.05)
        + (0.05 if scan.git.changed_files else 0.0),
    )
    level = "standard" if confidence >= 0.5 else "conservative"
    if len(experiment_paths) >= 2:
        level = "conservative"

    candidate = Candidate(
        id="CAND-001",
        title_zh=title_zh,
        title_en=title_en,
        technical_problem=_problem_from_claims(scan, claims, units),
        technical_solution=_solution_from_scan(scan, units, claims),
        technical_effect=_effect_from_experiments(scan, claims, units),
        evidence_paths=evidence_paths,
        sensitive_evidence=experiment_paths,
        confidence=round(confidence, 2),
        recommended_disclosure_level=level,
    )
    return [candidate]
