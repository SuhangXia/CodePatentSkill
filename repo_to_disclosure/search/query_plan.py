"""Sanitized prior-art query plan generation."""

from __future__ import annotations

from repo_to_disclosure.models import Candidate, ScanBundle, SecurityReport
from repo_to_disclosure.search.offline_keyword_builder import build_keywords
from repo_to_disclosure.search.search_redaction import safe_query_terms, sanitize_query_text
from repo_to_disclosure.security.redactor import redact_text


POINT_CLOUD_TERMS = ("point", "cloud", "render", "gaussian", "entropy", "compression", "rate", "lambda")
ROBOT_TERMS = ("robot", "tcp", "calibration", "flange", "needle", "puncture")
REGISTRATION_TERMS = ("registration", "fiducial", "marker", "steel", "ball", "landmark")


def _scan_text(scan: ScanBundle, candidates: list[Candidate]) -> str:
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
    for file_summary in scan.files[:30]:
        parts.append(file_summary.excerpt[:500])
    return " ".join(parts).lower()


def _domain_terms(scan: ScanBundle, candidates: list[Candidate]) -> tuple[list[str], list[str]]:
    text = _scan_text(scan, candidates)
    if any(term in text for term in POINT_CLOUD_TERMS):
        return (
            [
                "动态点云压缩",
                "多尺度时序上下文",
                "熵编码概率估计",
                "可变码率控制",
                "渲染导向特征重建",
            ],
            [
                "dynamic point cloud compression",
                "multi-scale temporal context entropy coding",
                "lambda conditioned variable bitrate control",
                "rendering oriented feature reconstruction",
            ],
        )
    if any(term in text for term in ROBOT_TERMS):
        return (
            ["医疗机器人 TCP 标定", "工具中心点标定", "法兰坐标系变换", "手术导航坐标链"],
            [
                "puncture robot TCP calibration",
                "tool center point calibration flange transform",
                "surgical navigation coordinate chain",
            ],
        )
    if any(term in text for term in REGISTRATION_TERMS):
        return (
            ["标记球影像配准", "球心拟合", "刚体点集配准", "医学影像标记物定位"],
            [
                "metal ball image registration",
                "sphere center fitting fiducial registration",
                "rigid point set registration medical image navigation",
            ],
        )
    return (
        ["本地算法流程", "技术效果映射", "软件模块化处理", "敏感信息脱敏"],
        [
            "local algorithm workflow",
            "technical effect mapping",
            "software module processing",
            "confidential information redaction",
        ],
    )


def build_allowed_queries(scan: ScanBundle, candidates: list[Candidate], redaction_level: str = "high") -> list[str]:
    """Return Chinese sanitized queries for backward-compatible callers."""
    chinese_queries, _english_queries = build_query_sets(scan, candidates, redaction_level=redaction_level)
    return chinese_queries


def build_query_sets(
    scan: ScanBundle,
    candidates: list[Candidate],
    redaction_level: str = "high",
) -> tuple[list[str], list[str]]:
    chinese_terms, english_terms = _domain_terms(scan, candidates)
    local_keywords = safe_query_terms(build_keywords(scan, candidates), level=redaction_level)

    chinese_queries: list[str] = []
    english_queries: list[str] = []
    for term in chinese_terms + local_keywords[:4]:
        chinese_queries.append(f"{term} 现有技术 技术效果")
        chinese_queries.append(f"{term} 专利 文献 技术问题")
    for term in english_terms:
        english_queries.append(f"{term} prior art technical effect")
        english_queries.append(f"{term} patent literature method")

    return (
        _dedupe_sanitized(chinese_queries, redaction_level)[:10],
        _dedupe_sanitized(english_queries, redaction_level)[:10],
    )


def _dedupe_sanitized(items: list[str], redaction_level: str) -> list[str]:
    cleaned: list[str] = []
    for item in items:
        sanitized = sanitize_query_text(item, level=redaction_level)
        sanitized = redact_text(sanitized, level="high")
        if sanitized and sanitized not in cleaned:
            cleaned.append(sanitized)
    return cleaned


def _search_dimensions(scan: ScanBundle, candidates: list[Candidate]) -> list[str]:
    text = _scan_text(scan, candidates)
    dimensions = ["技术问题", "技术方案流程", "输入输出关系", "技术效果", "可替代实施方式"]
    if any(term in text for term in POINT_CLOUD_TERMS):
        dimensions.extend(["点云压缩", "时序上下文建模", "熵编码", "码率控制", "渲染质量"])
    elif any(term in text for term in ROBOT_TERMS):
        dimensions.extend(["机器人标定", "坐标系变换", "手术导航", "TCP 误差验证"])
    elif any(term in text for term in REGISTRATION_TERMS):
        dimensions.extend(["影像标记物识别", "球心拟合", "刚体点集配准", "配准误差评估"])
    else:
        dimensions.extend(["软件算法模块", "工程化处理", "安全脱敏"])
    return dimensions


def render_query_plan(
    scan: ScanBundle,
    candidates: list[Candidate],
    security_report: SecurityReport | None = None,
    redaction_level: str = "high",
) -> str:
    chinese_queries, english_queries = build_query_sets(scan, candidates, redaction_level=redaction_level)
    dimensions = _search_dimensions(scan, candidates)

    lines = [
        "# 查新检索计划",
        "",
        "本计划仅用于本地生成可人工复核的脱敏检索词，不会发送网络请求。任何外部检索都必须由负责人复核后手动执行。",
        "",
        "## 允许外发的脱敏检索词",
        "",
        "### 中文检索词",
    ]
    for index, query in enumerate(chinese_queries or ["相关技术 现有技术 技术效果"], start=1):
        lines.append(f"{index}. {query}")

    lines.extend(["", "### English Search Queries"])
    for index, query in enumerate(english_queries or ["related technology prior art technical effect"], start=1):
        lines.append(f"{index}. {query}")

    lines.extend(
        [
            "",
            "## 不允许外发的信息",
            "- 源代码、长代码片段、完整函数实现或可复现核心算法的逐行流程。",
            "- 函数名、类名、内部模块名、内部路径、绝对路径、数据集路径和构建产物路径。",
            "- 精确未公开实验数值、benchmark 表格、消融日志和客户交付指标。",
            "- 客户、合作方、供应商、公司内部项目代号、保密标记和 NDA 信息。",
            "- 完整算法 pipeline、未公开论文草稿、under-review/rebuttal/camera-ready 文字。",
            "- API key、访问令牌、邮箱和任何可关联真实人员或系统的凭据。",
            "",
            "## 检索维度",
        ]
    )
    for dimension in dimensions:
        lines.append(f"- {sanitize_query_text(dimension, level=redaction_level)}")

    lines.extend(
        [
            "",
            "## 可能的 IPC/CPC 方向",
            "本地启发式无法可靠判断 IPC/CPC，建议由专利代理人结合最终权利要求确认。",
            "",
            "## 人工审批提醒",
            "- 检索前先复核 `secret_risk_report.md` 和本文件。",
            "- 仅复制“允许外发的脱敏检索词”，不得复制仓库内容、路径、函数名或实验原始数据。",
            "- 如检索词仍能反推出内部方案，请进一步泛化后再外发。",
        ]
    )
    if security_report:
        lines.append(f"- 本地敏感项计数：{sum(security_report.counts_by_category.values())}。")
    lines.append("")
    return redact_text("\n".join(lines), level="high")
