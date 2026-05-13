"""Shared data models for CodePatentSkill."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, is_dataclass
from typing import Any


@dataclass
class FileSummary:
    path: str
    language: str
    size: int
    sha256: str
    excerpt: str
    purpose: str


@dataclass
class FunctionSummary:
    name: str
    lineno: int
    docstring: str
    is_algorithmic: bool


@dataclass
class ClassSummary:
    name: str
    lineno: int
    docstring: str
    methods: list[str] = field(default_factory=list)
    is_algorithmic: bool = False


@dataclass
class PythonAstSummary:
    path: str
    imports: list[str] = field(default_factory=list)
    classes: list[ClassSummary] = field(default_factory=list)
    functions: list[FunctionSummary] = field(default_factory=list)
    module_docstring: str = ""
    algorithm_units: list[str] = field(default_factory=list)


@dataclass
class GitSummary:
    is_git_repo: bool = False
    current_branch: str = ""
    latest_commit: str = ""
    changed_files: list[str] = field(default_factory=list)
    diff_summary: str = ""


@dataclass
class MetricSummary:
    name: str
    min_value: float | None = None
    max_value: float | None = None
    count: int = 0
    sensitive: bool = True


@dataclass
class ExperimentSummary:
    path: str
    metrics: list[MetricSummary] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class SecretFinding:
    category: str
    severity: str
    path: str
    line: int | None
    excerpt: str
    recommendation_zh: str


@dataclass
class Candidate:
    id: str
    title_zh: str
    title_en: str
    technical_problem: str
    technical_solution: str
    technical_effect: str
    evidence_paths: list[str] = field(default_factory=list)
    sensitive_evidence: list[str] = field(default_factory=list)
    confidence: float = 0.3
    recommended_disclosure_level: str = "conservative"


@dataclass
class NoveltyScore:
    candidate_id: str
    novelty_signal: int
    technical_effect_signal: int
    implementation_specificity: int
    disclosure_readiness: int
    infringement_observability: int
    secrecy_risk: int
    explanations_zh: dict[str, str] = field(default_factory=dict)


@dataclass
class ScanBundle:
    repo_root: str
    module: str
    files: list[FileSummary] = field(default_factory=list)
    ast_summaries: list[PythonAstSummary] = field(default_factory=list)
    git: GitSummary = field(default_factory=GitSummary)
    experiments: list[ExperimentSummary] = field(default_factory=list)


@dataclass
class SecurityReport:
    findings: list[SecretFinding] = field(default_factory=list)
    counts_by_severity: dict[str, int] = field(default_factory=dict)
    counts_by_category: dict[str, int] = field(default_factory=dict)
    recommended_disclosure_version: str = "standard"


@dataclass
class GenerationResult:
    disclosure_markdown: str
    invention_points_markdown: str
    reviewer_questions_markdown: str
    mermaid_markdown: str
    source_trace_map: dict[str, Any] = field(default_factory=dict)


def to_plain(value: Any) -> Any:
    """Convert dataclasses and containers into JSON-serializable primitives."""
    if is_dataclass(value):
        return {k: to_plain(v) for k, v in asdict(value).items()}
    if isinstance(value, dict):
        return {str(k): to_plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_plain(v) for v in value]
    return value
