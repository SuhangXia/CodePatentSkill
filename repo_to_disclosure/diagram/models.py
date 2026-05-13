"""Data models for disclosure figure generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DiagramNode:
    id: str
    label: str
    group: str = ""


@dataclass
class DiagramEdge:
    source: str
    target: str
    label: str = ""


@dataclass
class FigureSpec:
    figure_id: str
    title_zh: str
    figure_type: str
    filename_stem: str
    caption_zh: str
    nodes: list[DiagramNode] = field(default_factory=list)
    edges: list[DiagramEdge] = field(default_factory=list)
    style: str = "patent"
    source_files: list[str] = field(default_factory=list)
    source_evidence: list[str] = field(default_factory=list)
    sensitivity: str = "low"
    redaction_level: str = "medium"
    insert_after_section: str = ""
    notes_zh: str = "该图仅展示高层模块关系，不包含源码、路径或未公开实验数值。"


@dataclass
class DiagramSafetyFinding:
    severity: str
    category: str
    figure_id: str
    location: str
    excerpt: str
    recommendation_zh: str


@dataclass
class DiagramSafetyReport:
    conclusion: str
    findings: list[DiagramSafetyFinding] = field(default_factory=list)


@dataclass
class FigureOutputResult:
    written_files: list[str]
    specs: list[FigureSpec]
    captions_markdown: str
    prompts_markdown: str
    manifest: dict[str, Any]
    safety_report_markdown: str
    safety_report: DiagramSafetyReport
