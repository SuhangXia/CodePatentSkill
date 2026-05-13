"""Map observed metrics and project hints into Chinese technical effects."""

from __future__ import annotations

from repo_to_disclosure.models import ExperimentSummary, MetricSummary


EFFECT_BY_METRIC = {
    "latency": "降低时延，提升实时性",
    "fps": "提高处理帧率，提升实时处理能力",
    "memory": "降低内存占用，改善部署效率",
    "bpp": "降低码率或存储开销",
    "psnr": "提升重建或渲染质量",
    "ssim": "提升结构相似性与重建质量",
    "ms-ssim": "提升多尺度结构相似性",
    "msssim": "提升多尺度结构相似性",
    "lpips": "提升感知质量",
    "mae": "降低预测误差，提高预测精度",
    "accuracy": "提高预测或分类准确率",
    "auc": "提高排序或分类判别能力",
    "success_rate": "提升任务成功率",
}


def effect_for_metric(metric_name: str) -> str:
    key = metric_name.lower().replace("_", "-")
    return EFFECT_BY_METRIC.get(key, EFFECT_BY_METRIC.get(key.replace("-", ""), "改善目标技术指标"))


def summarize_metric_safely(metric: MetricSummary) -> str:
    effect = effect_for_metric(metric.name)
    if metric.count <= 1:
        return f"{metric.name} 指标提示可{effect}"
    return f"{metric.name} 指标在多组实验中提示可{effect}"


def map_experiments_to_effects(experiments: list[ExperimentSummary]) -> list[str]:
    effects: list[str] = []
    seen: set[str] = set()
    for experiment in experiments:
        for metric in experiment.metrics:
            text = summarize_metric_safely(metric)
            if text not in seen:
                seen.add(text)
                effects.append(text)
    return effects
