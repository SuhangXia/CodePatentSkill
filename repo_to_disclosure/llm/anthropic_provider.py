"""Anthropic provider interface placeholder."""

from __future__ import annotations

import os

from repo_to_disclosure.llm.base import LLMProvider, ProviderUnavailable, external_guard


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def is_configured(self) -> bool:
        return bool(os.environ.get("ANTHROPIC_API_KEY"))

    def generate(self, prompt: str, *, allow_external: bool = False) -> str:
        del prompt
        external_guard(allow_external)
        if not self.is_configured():
            raise ProviderUnavailable("未设置 ANTHROPIC_API_KEY；当前仅生成本地输出。")
        raise ProviderUnavailable("本地优先版本未实现 Anthropic 网络调用。")
