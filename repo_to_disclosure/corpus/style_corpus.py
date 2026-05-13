"""Local patent-corpus alignment and style profiling.

The functions in this module intentionally stay local-only. They read patent
draft files and source-code identifiers, then produce compact alignment and
style reports without copying raw source code into outputs.
"""

from __future__ import annotations

import json
import math
import re
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree

from repo_to_disclosure.io_utils import ensure_dir, write_json, write_text


TEXT_EXTENSIONS = {".docx", ".txt", ".md", ".pdf", ".doc"}
SOURCE_EXTENSIONS = {".cpp", ".cxx", ".cc", ".c", ".h", ".hpp", ".py", ".ui", ".md"}
IGNORE_PARTS = {".git", "__pycache__", "build", "dist", ".venv", "venv", "node_modules"}
VENDOR_PARTS = {
    "opencv4",
    "opencv2",
    "robotapi",
    "release",
    "debug",
    "lib",
    "api",
}
EXCLUDE_NAME_TOKENS = (
    "~$",
    ".~",
    "空白",
    "模板",
    "权利要求",
    "替换页",
    "审查意见",
    "陈述意见",
    "流程图",
    "flowchart",
    "插图",
    "图示",
    "ppt",
    "autosaved",
    "draft",
    "费用",
    "合同",
    "软件著作权",
    "软著",
)
DISCLOSURE_HINTS = (
    "技术交底",
    "发明",
    "专利",
    "一种",
    "方法",
    "系统",
    "装置",
    "申请文件",
)


DOMAIN_ALIASES: dict[str, tuple[str, ...]] = {
    "tcp_calibration": (
        "tcp",
        "工具中心点",
        "末端执行器",
        "末端器械",
        "法兰",
        "tool center",
        "flange",
        "probe",
        "instrument calibration",
        "calibration",
    ),
    "robot_hand_eye": (
        "手眼标定",
        "眼在手上",
        "hand eye",
        "handeye",
        "camera calibration",
        "robot registration",
        "base rf",
        "end rf",
    ),
    "metal_ball_registration": (
        "金属球",
        "钢球",
        "标记球",
        "定位标记",
        "marker",
        "fiducial",
        "metal ball",
        "sphere",
        "landmark",
        "vtklandmark",
        "connectivity",
    ),
    "image_registration": (
        "配准",
        "registration",
        "icp",
        "point set",
        "landmark",
        "surface matching",
        "rigid transform",
        "vtktransform",
    ),
    "navigation_tracking": (
        "导航",
        "光学跟踪",
        "跟踪",
        "reference",
        "navigation",
        "tracking",
        "camera",
        "ndi",
        "vega",
    ),
    "puncture_robot": (
        "穿刺",
        "肺穿刺",
        "针",
        "needle",
        "puncture",
        "biopsy",
        "trajectory",
        "target point",
    ),
    "respiration_phase": (
        "呼吸",
        "相位",
        "多点监测",
        "breath",
        "respiration",
        "phase",
        "monitor",
    ),
    "pose_planning": (
        "最优位姿",
        "预计算",
        "规划",
        "pose",
        "planning",
        "optimizer",
        "collision",
        "cost",
        "reachable",
    ),
    "drr_mpr_projection": (
        "drr",
        "mpr",
        "dr",
        "x光",
        "投影",
        "射线",
        "projection",
        "ray",
        "slice",
        "volume rendering",
    ),
    "implant_hip": (
        "髋臼",
        "髋关节",
        "假体",
        "髋臼杯",
        "股骨",
        "implant",
        "acetabulum",
        "cup",
        "hip",
        "tha",
        "femur",
    ),
    "visualization": (
        "可视化",
        "显示",
        "renderer",
        "visualization",
        "overlay",
        "vtk",
        "mitk",
    ),
    "collision_detection": (
        "碰撞",
        "防碰撞",
        "collision",
        "distance",
        "obstacle",
    ),
    "mixed_reality": (
        "mr",
        "ar",
        "增强现实",
        "混合现实",
        "hololens",
        "光学跟踪相机",
    ),
}


STYLE_MARKERS = {
    "coordinate_systems": ("坐标系", "齐次变换", "变换矩阵", "旋转矩阵", "平移向量"),
    "formulas": ("$$", "\\(", "\\[", "矩阵", "argmin", "min", "误差"),
    "figures": ("附图", "图1", "流程图", "示意图", "系统框图"),
    "embodiments": ("具体实施方式", "实施例", "步骤", "S1", "S2"),
    "claims_hints": ("保护点", "权利要求", "本发明", "有益效果"),
}


@dataclass
class PatentSample:
    path: str
    title: str
    text_excerpt: str
    tags: list[str] = field(default_factory=list)
    style_markers: dict[str, int] = field(default_factory=dict)
    text_length: int = 0


@dataclass
class CodeAlgorithm:
    path: str
    identifiers: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    score_hint: int = 0


@dataclass
class Alignment:
    patent_path: str
    patent_title: str
    patent_tags: list[str]
    matches: list[dict[str, object]]
    confidence: str


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _safe_excerpt(text: str, limit: int = 500) -> str:
    return _clean_text(text)[:limit]


def _split_identifier(identifier: str) -> list[str]:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", identifier)
    return [part.lower() for part in re.split(r"[^A-Za-z0-9\u4e00-\u9fff]+", spaced) if len(part) >= 2]


def _tokenize(text: str) -> set[str]:
    tokens: set[str] = set()
    lowered = text.lower()
    for raw in re.split(r"[^A-Za-z0-9\u4e00-\u9fff]+", lowered):
        if len(raw) >= 2:
            tokens.add(raw)
            tokens.update(_split_identifier(raw))
    for tag, aliases in DOMAIN_ALIASES.items():
        for alias in aliases:
            if alias.lower() in lowered:
                tokens.add(tag)
                tokens.update(_split_identifier(alias))
    return tokens


def _tags_for_text(text: str) -> list[str]:
    lowered = text.lower()
    tags = []
    for tag, aliases in DOMAIN_ALIASES.items():
        if any(alias.lower() in lowered for alias in aliases):
            tags.append(tag)
    return sorted(tags)


def _style_markers(text: str) -> dict[str, int]:
    return {name: sum(text.count(marker) for marker in markers) for name, markers in STYLE_MARKERS.items()}


def _xml_text(xml: bytes) -> str:
    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError:
        return ""
    chunks = []
    for node in root.iter():
        if node.text and node.tag.endswith("}t"):
            chunks.append(node.text)
    return " ".join(chunks)


def _docx_text(path: Path) -> str:
    chunks: list[str] = []
    try:
        with zipfile.ZipFile(path) as archive:
            names = [
                name
                for name in archive.namelist()
                if name.startswith("word/") and name.endswith(".xml") and any(part in name for part in ("document", "header", "footer", "footnotes"))
            ]
            for name in names:
                chunks.append(_xml_text(archive.read(name)))
    except (OSError, zipfile.BadZipFile):
        return ""
    return _clean_text(" ".join(chunks))


def _pptx_text(path: Path) -> str:
    chunks: list[str] = []
    try:
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.startswith("ppt/slides/") and name.endswith(".xml"):
                    chunks.append(_xml_text(archive.read(name)))
    except (OSError, zipfile.BadZipFile):
        return ""
    return _clean_text(" ".join(chunks))


def _pdf_text(path: Path, limit_pages: int = 12) -> str:
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception:
        return ""
    try:
        reader = PdfReader(str(path))
    except Exception:
        return ""
    chunks = []
    for page in reader.pages[:limit_pages]:
        try:
            chunks.append(page.extract_text() or "")
        except Exception:
            continue
    return _clean_text(" ".join(chunks))


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return _docx_text(path)
    if suffix == ".pptx":
        return _pptx_text(path)
    if suffix == ".pdf":
        return _pdf_text(path)
    if suffix in {".txt", ".md"}:
        try:
            return path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
    return ""


def _title_from_path_and_text(path: Path, text: str) -> str:
    stem = path.stem
    path_title = re.sub(r"^\d{8}[_-]?", "", stem)
    path_title = re.sub(r"^([A-Z]{2,}\d+[A-Z]*[-._]?)", "", path_title)
    path_title = re.sub(r"^[\d、.（）()稿修订批注_-]+", "", path_title)
    path_title = re.sub(r"[-_](夏苏杭|杨钱俊|张宇轩|李鑫盛|毛海婷|马骁扬|陈钊祥|谷坤|李煜疆|张子健|郑李洋).*$", "", path_title)
    if any(token in path_title for token in ("一种", "方法", "系统", "装置")) and len(path_title) >= 6:
        return path_title[:80]

    candidates = []
    for line in re.split(r"[\r\n。；;]", text[:2500]):
        clean = _clean_text(line)
        if any(token in clean for token in ("背景技术", "权利要求", "附图", "具体实施方式", "简要说明", "其特征在于")):
            continue
        if 6 <= len(clean) <= 80 and any(token in clean for token in ("一种", "发明名称", "技术名称", "方法", "系统", "装置")):
            candidates.append(clean)
    if candidates:
        title = candidates[0]
        title = re.sub(r"^(发明名称|技术名称)[:：]?", "", title).strip()
        return title[:80]
    return path_title[:80] or path.stem[:80]


def is_disclosure_like(path: Path) -> bool:
    name = f"{path.name} {path.parent.name}"
    lower = name.lower()
    if path.suffix.lower() not in TEXT_EXTENSIONS:
        return False
    if any(part in IGNORE_PARTS for part in path.parts):
        return False
    if any(token.lower() in lower for token in EXCLUDE_NAME_TOKENS):
        return False
    return any(token.lower() in lower for token in DISCLOSURE_HINTS)


def discover_patent_samples(paths: Iterable[str | Path], max_samples: int | None = None) -> list[PatentSample]:
    samples: list[PatentSample] = []
    for raw_path in paths:
        root = Path(raw_path)
        if not root.exists():
            continue
        files = [root] if root.is_file() else [item for item in root.rglob("*") if item.is_file()]
        for path in sorted(files, key=lambda item: str(item).lower()):
            if not is_disclosure_like(path):
                continue
            text = extract_text(path)
            title = _title_from_path_and_text(path, text)
            combined = f"{path.name} {path.parent.name} {title} {text[:6000]}"
            samples.append(
                PatentSample(
                    path=str(path),
                    title=title,
                    text_excerpt=_safe_excerpt(text),
                    tags=_tags_for_text(combined),
                    style_markers=_style_markers(text),
                    text_length=len(text),
                )
            )
            if max_samples and len(samples) >= max_samples:
                return samples
    return samples


def _read_source_excerpt(path: Path, max_bytes: int = 80_000) -> str:
    try:
        data = path.read_bytes()[:max_bytes]
    except OSError:
        return ""
    if b"\x00" in data:
        return ""
    return data.decode("utf-8", errors="replace")


def _extract_identifiers(path: Path, text: str) -> list[str]:
    identifiers = set()
    identifiers.update(path.stem.split("."))
    patterns = [
        r"\bclass\s+([A-Za-z_][A-Za-z0-9_]*)",
        r"\bstruct\s+([A-Za-z_][A-Za-z0-9_]*)",
        r"\b(?:void|bool|int|double|float|auto|QString|QVector|std::vector|mitk::\w+|vtk\w+\*?)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(",
        r"\bvoid\s+([A-Za-z_][A-Za-z0-9_:]*)::([A-Za-z_][A-Za-z0-9_]*)\s*\(",
        r"\bconnect\s*\([^,]+,\s*&?[A-Za-z0-9_:]+::([A-Za-z_][A-Za-z0-9_]*)",
    ]
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            identifiers.update(part for part in match.groups() if part)
    interesting = []
    for item in identifiers:
        parts = _split_identifier(item)
        if len(item) >= 4 and any(token in " ".join(parts) for token in ("reg", "calib", "tcp", "drr", "mpr", "robot", "nav", "needle", "implant", "marker", "ball", "breath", "pose")):
            interesting.append(item)
    return sorted(set(interesting))[:40]


def discover_code_algorithms(repo: str | Path, max_file_size: int = 2_000_000) -> list[CodeAlgorithm]:
    root = Path(repo)
    algorithms: list[CodeAlgorithm] = []
    for path in sorted((item for item in root.rglob("*") if item.is_file()), key=lambda item: str(item).lower()):
        lower_parts = {part.lower() for part in path.parts}
        if lower_parts & IGNORE_PARTS or lower_parts & VENDOR_PARTS:
            continue
        if path.suffix.lower() not in SOURCE_EXTENSIONS:
            continue
        try:
            if path.stat().st_size > max_file_size:
                continue
        except OSError:
            continue
        rel = path.relative_to(root).as_posix()
        text = _read_source_excerpt(path)
        combined = f"{rel} {text[:16000]}"
        tags = _tags_for_text(combined)
        identifiers = _extract_identifiers(path, text)
        if not tags and not identifiers:
            continue
        score_hint = len(tags) * 5 + len(identifiers)
        algorithms.append(CodeAlgorithm(path=rel, identifiers=identifiers, tags=tags, score_hint=score_hint))
    return sorted(algorithms, key=lambda item: (-item.score_hint, item.path))


def _match_score(sample: PatentSample, algorithm: CodeAlgorithm) -> float:
    patent_tokens = _tokenize(f"{sample.title} {' '.join(sample.tags)} {sample.text_excerpt}")
    code_tokens = _tokenize(f"{algorithm.path} {' '.join(algorithm.tags)} {' '.join(algorithm.identifiers)}")
    if not patent_tokens or not code_tokens:
        return 0.0
    tag_overlap = len(set(sample.tags) & set(algorithm.tags))
    overlap = len(patent_tokens & code_tokens)
    id_bonus = sum(1 for identifier in algorithm.identifiers if any(part in patent_tokens for part in _split_identifier(identifier)))
    path = algorithm.path.lower()
    title = sample.title.lower()
    path_bonus = 0.0
    if any(token in title for token in ("穿刺", "肺")) and "puncture" in path:
        path_bonus += 8
    if any(token in title for token in ("牙", "口腔", "cbct")) and "dental" in path:
        path_bonus += 6
    if any(token in title for token in ("髋", "假体", "股骨")) and any(token in path for token in ("hip", "tha", "implant")):
        path_bonus += 7
    if any(token in title for token in ("神经", "脑")) and "neurosurgery" in path:
        path_bonus += 7
    if any(token in title for token in ("脊柱", "椎")) and "spine" in path:
        path_bonus += 7
    if "呼吸" in title and "breath" in path:
        path_bonus += 10
    if "最优位姿" in title and any(token in path for token in ("navigation", "pose")):
        path_bonus += 8
    return tag_overlap * 8 + overlap * 1.5 + min(id_bonus, 8) + path_bonus + math.log1p(algorithm.score_hint)


def align_patents_to_code(samples: list[PatentSample], algorithms: list[CodeAlgorithm], top_n: int = 5) -> list[Alignment]:
    alignments: list[Alignment] = []
    for sample in samples:
        scored = []
        for algorithm in algorithms:
            score = _match_score(sample, algorithm)
            if score > 3:
                scored.append((score, algorithm))
        scored.sort(key=lambda item: item[0], reverse=True)
        matches = [
            {
                "score": round(score, 2),
                "path": algorithm.path,
                "tags": algorithm.tags,
                "identifiers": algorithm.identifiers[:12],
            }
            for score, algorithm in scored[:top_n]
        ]
        best = scored[0][0] if scored else 0.0
        confidence = "high" if best >= 28 else "medium" if best >= 16 else "low" if best > 0 else "unmatched"
        alignments.append(Alignment(sample.path, sample.title, sample.tags, matches, confidence))
    return alignments


def build_style_profile(samples: list[PatentSample]) -> dict[str, object]:
    marker_totals: Counter[str] = Counter()
    tag_totals: Counter[str] = Counter()
    lengths = []
    for sample in samples:
        marker_totals.update(sample.style_markers)
        tag_totals.update(sample.tags)
        if sample.text_length:
            lengths.append(sample.text_length)
    avg_length = int(sum(lengths) / len(lengths)) if lengths else 0
    return {
        "sample_count": len(samples),
        "average_text_length": avg_length,
        "dominant_domains": tag_totals.most_common(20),
        "style_markers": dict(marker_totals),
        "recommended_generation_style": [
            "采用“技术领域-背景技术-发明内容-附图说明-具体实施方式-有益效果-保护点提示”的专利交底结构。",
            "对导航、配准、标定、投影、规划类算法，优先写明坐标系定义、齐次变换链、目标函数和误差评价公式。",
            "具体实施方式使用 S1/S2/S3 步骤化表达，并将软件模块、输入输出、阈值/误差控制和失败重试策略分开说明。",
            "附图说明使用图1、图2、图3的专利式语言，避免源码路径、函数名和未公开数据。",
            "建议保护点保持非法律化提示，不写成正式权利要求。",
        ],
    }


def render_alignment_markdown(alignments: list[Alignment], style_profile: dict[str, object]) -> str:
    lines = [
        "# 本地专利交底书与代码算法对齐报告",
        "",
        "本报告由本地离线分析生成，仅用于内部样本对齐和 skill 调优；未调用外部 API，未执行被分析仓库代码。",
        "",
        "## 样本风格画像",
        "",
        f"- 样本数量：{style_profile.get('sample_count', 0)}",
        f"- 平均文本长度：{style_profile.get('average_text_length', 0)}",
        f"- 高频技术域：{', '.join(name for name, _ in style_profile.get('dominant_domains', [])[:12])}",
        "",
        "## 一一对应候选表",
        "",
        "| 序号 | 技术交底书 | 技术域 | 匹配置信度 | 最相关代码算法/模块 |",
        "|---:|---|---|---|---|",
    ]
    for index, alignment in enumerate(alignments, start=1):
        if alignment.matches:
            top = alignment.matches[0]
            module = f"{top['path']}（score={top['score']}）"
        else:
            module = "未在代码仓库中找到强对应模块"
        tags = ", ".join(alignment.patent_tags[:6]) or "未识别"
        lines.append(f"| {index} | {alignment.patent_title} | {tags} | {alignment.confidence} | {module} |")
    lines.extend(["", "## 逐项匹配证据", ""])
    for index, alignment in enumerate(alignments, start=1):
        lines.append(f"### {index}. {alignment.patent_title}")
        lines.append(f"- 文档路径：`{alignment.patent_path}`")
        lines.append(f"- 技术域：{', '.join(alignment.patent_tags) or '未识别'}")
        lines.append(f"- 置信度：{alignment.confidence}")
        if not alignment.matches:
            lines.append("- 匹配结果：未找到强对应代码模块，建议人工复核该交底书是否来自其他仓库或硬件结构设计。")
        else:
            lines.append("- 候选代码模块：")
            for match in alignment.matches:
                identifiers = ", ".join(match["identifiers"][:8]) if match["identifiers"] else "未提取"
                lines.append(f"  - `{match['path']}`；score={match['score']}；tags={', '.join(match['tags']) or '未识别'}；identifiers={identifiers}")
        lines.append("")
    return "\n".join(lines)


def render_style_profile_markdown(style_profile: dict[str, object]) -> str:
    lines = [
        "# 技术交底书样本风格画像",
        "",
        "## 生成策略",
        "",
    ]
    for item in style_profile.get("recommended_generation_style", []):
        lines.append(f"- {item}")
    lines.extend(["", "## 技术域分布", ""])
    for name, count in style_profile.get("dominant_domains", []):
        lines.append(f"- {name}: {count}")
    lines.extend(["", "## 写作特征计数", ""])
    for name, count in sorted(style_profile.get("style_markers", {}).items()):
        lines.append(f"- {name}: {count}")
    return "\n".join(lines)


def run_style_alignment(
    repo: str | Path,
    patent_dirs: list[str | Path],
    output_dir: str | Path,
    *,
    max_samples: int | None = None,
) -> dict[str, object]:
    output = ensure_dir(output_dir)
    samples = discover_patent_samples(patent_dirs, max_samples=max_samples)
    algorithms = discover_code_algorithms(repo)
    alignments = align_patents_to_code(samples, algorithms)
    style_profile = build_style_profile(samples)
    payload = {
        "repo": str(repo),
        "patent_dirs": [str(item) for item in patent_dirs],
        "sample_count": len(samples),
        "algorithm_count": len(algorithms),
        "alignments": [
            {
                "patent_path": item.patent_path,
                "patent_title": item.patent_title,
                "patent_tags": item.patent_tags,
                "confidence": item.confidence,
                "matches": item.matches,
            }
            for item in alignments
        ],
        "style_profile": style_profile,
    }
    write_json(output / "style_alignment.json", payload)
    write_text(output / "patent_code_alignment.md", render_alignment_markdown(alignments, style_profile))
    write_json(output / "style_profile.json", style_profile)
    write_text(output / "style_profile.md", render_style_profile_markdown(style_profile))
    return payload
