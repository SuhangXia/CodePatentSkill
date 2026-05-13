"""Build local technical keywords for prior-art planning."""

from __future__ import annotations

from repo_to_disclosure.invention.tech_effect_mapper import effect_for_metric
from repo_to_disclosure.models import Candidate, ScanBundle


GENERIC_KEYWORDS = {
    "entropy": ["熵模型", "码率优化", "概率建模"],
    "compression": ["神经压缩", "压缩编码", "率失真优化"],
    "quantization": ["量化", "量化误差控制", "码率失真优化"],
    "encoder": ["编码器", "特征编码", "输入表示"],
    "decoder": ["解码器", "重建网络", "输出重建"],
    "attention": ["注意力机制", "特征融合", "上下文建模"],
    "planner": ["任务规划", "自适应规划", "自适应控制"],
    "controller": ["控制器", "闭环控制", "策略调节"],
    "rendering": ["渲染质量", "重建优化", "图像重建"],
    "gaussian": ["高斯表示", "三维重建", "场景表示"],
}


def build_keywords(scan: ScanBundle, candidates: list[Candidate]) -> list[str]:
    keywords: list[str] = []
    text = " ".join(
        [candidate.title_en + " " + candidate.title_zh for candidate in candidates]
        + [unit for summary in scan.ast_summaries for unit in summary.algorithm_units]
    ).lower()
    for token, mapped in GENERIC_KEYWORDS.items():
        if token in text:
            keywords.extend(mapped)
    for experiment in scan.experiments:
        for metric in experiment.metrics:
            keywords.append(effect_for_metric(metric.name))
    if not keywords:
        keywords.extend(["软件处理流程", "算法流程", "技术效果", "技术交底"])
    deduped: list[str] = []
    for keyword in keywords:
        if keyword not in deduped:
            deduped.append(keyword)
    return deduped[:16]
