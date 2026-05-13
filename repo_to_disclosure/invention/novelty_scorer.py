"""Heuristic novelty and disclosure-readiness scoring."""

from __future__ import annotations

from repo_to_disclosure.models import Candidate, NoveltyScore, ScanBundle


def _clamp(value: int) -> int:
    return max(1, min(5, value))


def score_candidate(candidate: Candidate, scan: ScanBundle) -> NoveltyScore:
    algorithm_units = sum(len(summary.algorithm_units) for summary in scan.ast_summaries)
    metric_count = sum(len(experiment.metrics) for experiment in scan.experiments)
    evidence_count = len(candidate.evidence_paths)
    sensitive_count = len(candidate.sensitive_evidence)

    novelty = _clamp(2 + min(2, algorithm_units // 2) + (1 if "自适应" in candidate.title_zh else 0))
    effect = _clamp(2 + min(2, metric_count) + (1 if "提升" in candidate.technical_effect else 0))
    specificity = _clamp(2 + min(2, evidence_count // 2))
    readiness = _clamp(2 + (1 if candidate.confidence >= 0.5 else 0) + (1 if evidence_count >= 2 else 0))
    observability = _clamp(2 + (1 if "流程" in candidate.technical_solution else 0) + (1 if metric_count else 0))
    secrecy = _clamp(1 + min(3, sensitive_count) + (1 if metric_count else 0))

    explanations = {
        "novelty_signal": f"基于算法单元、技术关键词和项目描述，初步新颖性信号为 {novelty}/5。",
        "technical_effect_signal": f"结合实验指标和效果描述，技术效果信号为 {effect}/5。",
        "implementation_specificity": f"证据路径和模块线索的具体程度为 {specificity}/5。",
        "disclosure_readiness": f"当前材料可支撑交底草稿的成熟度为 {readiness}/5。",
        "infringement_observability": f"从输入输出、流程或指标观察实施特征的可能性为 {observability}/5。",
        "secrecy_risk": f"敏感证据、指标和内部细节带来的保密风险为 {secrecy}/5。",
    }

    return NoveltyScore(
        candidate_id=candidate.id,
        novelty_signal=novelty,
        technical_effect_signal=effect,
        implementation_specificity=specificity,
        disclosure_readiness=readiness,
        infringement_observability=observability,
        secrecy_risk=secrecy,
        explanations_zh=explanations,
    )


def score_candidates(candidates: list[Candidate], scan: ScanBundle) -> list[NoveltyScore]:
    return [score_candidate(candidate, scan) for candidate in candidates]
