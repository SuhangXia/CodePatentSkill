"""Lightweight experiment log parsing with sensitivity-aware metric summaries."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

from repo_to_disclosure.io_utils import read_text_limited
from repo_to_disclosure.models import ExperimentSummary, FileSummary, MetricSummary


METRIC_NAMES = {
    "psnr",
    "ssim",
    "ms-ssim",
    "msssim",
    "lpips",
    "bpp",
    "fps",
    "latency",
    "memory",
    "accuracy",
    "success_rate",
    "mae",
    "auc",
}


def _is_metric_name(name: str) -> bool:
    normalized = name.lower().replace("_", "-")
    return normalized in METRIC_NAMES or normalized.replace("-", "") in METRIC_NAMES


def _to_float(value: Any) -> float | None:
    try:
        if isinstance(value, str):
            value = value.strip().rstrip("%")
        return float(value)
    except (TypeError, ValueError):
        return None


def _append_metric(values_by_metric: dict[str, list[float]], name: str, value: Any) -> None:
    number = _to_float(value)
    if number is not None:
        values_by_metric.setdefault(name, []).append(number)


def _summaries(values_by_metric: dict[str, list[float]]) -> list[MetricSummary]:
    summaries = []
    for name in sorted(values_by_metric):
        values = values_by_metric[name]
        if not values:
            continue
        summaries.append(
            MetricSummary(
                name=name,
                min_value=min(values),
                max_value=max(values),
                count=len(values),
                sensitive=True,
            )
        )
    return summaries


def _scan_csv(path: Path) -> list[MetricSummary]:
    text = read_text_limited(path)
    reader = csv.DictReader(text.splitlines())
    values_by_metric: dict[str, list[float]] = {}
    for row in reader:
        for name, value in row.items():
            if name and _is_metric_name(name):
                _append_metric(values_by_metric, name, value)
    return _summaries(values_by_metric)


def _collect_json_metrics(value: Any, values_by_metric: dict[str, list[float]]) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if _is_metric_name(str(key)):
                if isinstance(child, list):
                    for item in child:
                        _append_metric(values_by_metric, str(key), item)
                else:
                    _append_metric(values_by_metric, str(key), child)
            _collect_json_metrics(child, values_by_metric)
    elif isinstance(value, list):
        for item in value:
            _collect_json_metrics(item, values_by_metric)


def _scan_json(path: Path) -> list[MetricSummary]:
    try:
        data = json.loads(read_text_limited(path))
    except json.JSONDecodeError:
        return []
    values_by_metric: dict[str, list[float]] = {}
    _collect_json_metrics(data, values_by_metric)
    return _summaries(values_by_metric)


def _scan_text(path: Path) -> list[MetricSummary]:
    text = read_text_limited(path)
    values_by_metric: dict[str, list[float]] = {}
    pattern = re.compile(r"\b([A-Za-z][A-Za-z0-9_-]{1,30})\b\s*[:=]\s*(-?\d+(?:\.\d+)?)")
    for name, value in pattern.findall(text):
        if _is_metric_name(name):
            _append_metric(values_by_metric, name, value)
    return _summaries(values_by_metric)


def looks_like_experiment(path: str, purpose: str) -> bool:
    lowered = path.lower()
    return purpose == "experiment_log" or any(
        token in lowered for token in ("log", "logs", "ablation", "benchmark", "experiment", "metric")
    )


def scan_experiment_logs(file_summaries: list[FileSummary], repo_root: str | Path) -> list[ExperimentSummary]:
    root = Path(repo_root).resolve()
    summaries: list[ExperimentSummary] = []
    for file_summary in file_summaries:
        if not looks_like_experiment(file_summary.path, file_summary.purpose):
            continue
        path = root / file_summary.path
        suffix = path.suffix.lower()
        if suffix == ".csv":
            metrics = _scan_csv(path)
        elif suffix == ".json":
            metrics = _scan_json(path)
        else:
            metrics = _scan_text(path)
        if metrics:
            summaries.append(
                ExperimentSummary(
                    path=file_summary.path,
                    metrics=metrics,
                    notes=["检测到实验指标；精确未公开数值默认视为中高敏感信息。"],
                )
            )
    return summaries
