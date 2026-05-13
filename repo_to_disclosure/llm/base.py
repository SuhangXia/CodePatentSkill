"""Minimal provider interface for optional online mode."""

from __future__ import annotations

from abc import ABC, abstractmethod


class ProviderUnavailable(RuntimeError):
    """Raised when an external provider is not configured or not allowed."""


class LLMProvider(ABC):
    name = "base"

    @abstractmethod
    def is_configured(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def generate(self, prompt: str, *, allow_external: bool = False) -> str:
        raise NotImplementedError


def external_guard(allow_external: bool) -> None:
    if not allow_external:
        raise ProviderUnavailable("外部提供方调用需要先复核脱敏输出，并显式提供 --allow-external。")
