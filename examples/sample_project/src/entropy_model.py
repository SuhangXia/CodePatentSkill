"""Fictional dynamic point cloud entropy model used for local tests."""

from __future__ import annotations

import math


class MultiScaleTemporalEntropyModel:
    """Estimate entropy coding probabilities with temporal point-cloud context."""

    def __init__(self, base_lambda: float = 0.01) -> None:
        self.base_lambda = base_lambda

    def prepare_multiscale_context(self, point_features: list[float], rendering_features: list[float]) -> list[float]:
        """Create a compact multi-scale context from point and rendering features."""
        merged = point_features + rendering_features
        if not merged:
            return [0.0]
        mean = sum(merged) / len(merged)
        spread = max(merged) - min(merged)
        return [mean, spread, len(point_features) / max(1, len(merged))]

    def fuse_temporal_context(self, current_context: list[float], previous_context: list[float]) -> list[float]:
        """Fuse current-frame and previous-frame context for dynamic scenes."""
        width = max(len(current_context), len(previous_context))
        fused: list[float] = []
        for index in range(width):
            current = current_context[index] if index < len(current_context) else 0.0
            previous = previous_context[index] if index < len(previous_context) else current
            fused.append(0.7 * current + 0.3 * previous)
        return fused

    def estimate_symbol_probabilities(self, context: list[float]) -> list[float]:
        """Estimate normalized symbol probabilities for entropy coding."""
        logits = [math.tanh(value) for value in context]
        weights = [math.exp(value) for value in logits]
        total = sum(weights) or 1.0
        return [max(1e-6, weight / total) for weight in weights]

    def lambda_conditioned_rate_control(self, probabilities: list[float], rate_lambda: float | None = None) -> list[float]:
        """Adjust probabilities with a fictional lambda-conditioned bitrate controller."""
        lam = self.base_lambda if rate_lambda is None else rate_lambda
        adjusted = [max(1e-6, probability / (1.0 + lam)) for probability in probabilities]
        total = sum(adjusted) or 1.0
        return [value / total for value in adjusted]

    def encode_features(
        self,
        point_features: list[float],
        rendering_features: list[float],
        previous_context: list[float],
        rate_lambda: float | None = None,
    ) -> dict[str, list[float]]:
        """Encode point/rendering features into a fictional entropy-coded packet."""
        context = self.prepare_multiscale_context(point_features, rendering_features)
        temporal_context = self.fuse_temporal_context(context, previous_context)
        probabilities = self.estimate_symbol_probabilities(temporal_context)
        controlled = self.lambda_conditioned_rate_control(probabilities, rate_lambda)
        return {"symbols": temporal_context, "probabilities": controlled}

    def decode_features(self, packet: dict[str, list[float]]) -> list[float]:
        """Decode a fictional Gaussian/rendering-oriented output representation."""
        symbols = packet.get("symbols", [])
        probabilities = packet.get("probabilities", [])
        return [symbol * probabilities[index] for index, symbol in enumerate(symbols[: len(probabilities)])]


def encode_features(point_features: list[float], rendering_features: list[float]) -> dict[str, list[float]]:
    """Convenience wrapper for tests and disclosure extraction."""
    model = MultiScaleTemporalEntropyModel()
    return model.encode_features(point_features, rendering_features, previous_context=[0.0, 0.0, 0.0])


def decode_features(packet: dict[str, list[float]]) -> list[float]:
    """Convenience wrapper for decoding fictional feature packets."""
    return MultiScaleTemporalEntropyModel().decode_features(packet)


def estimate_symbol_probabilities(context: list[float]) -> list[float]:
    """Convenience wrapper for probability estimation."""
    return MultiScaleTemporalEntropyModel().estimate_symbol_probabilities(context)


def lambda_conditioned_rate_control(probabilities: list[float], rate_lambda: float) -> list[float]:
    """Convenience wrapper for lambda-conditioned variable bitrate control."""
    return MultiScaleTemporalEntropyModel().lambda_conditioned_rate_control(probabilities, rate_lambda)

