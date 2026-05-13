"""Ollama provider interface placeholder for local deployments."""

from __future__ import annotations

import os

from repo_to_disclosure.llm.base import LLMProvider, ProviderUnavailable, external_guard


class OllamaProvider(LLMProvider):
    name = "ollama"

    def is_configured(self) -> bool:
        return bool(os.environ.get("OLLAMA_HOST", "http://localhost:11434"))

    def generate(self, prompt: str, *, allow_external: bool = False) -> str:
        del prompt
        external_guard(allow_external)
        raise ProviderUnavailable("本地优先版本未在测试中执行 Ollama 调用；请使用离线启发式输出。")
