"""Deterministic local provider used by offline mode and tests."""

from __future__ import annotations

from repo_to_disclosure.llm.base import LLMProvider


class MockProvider(LLMProvider):
    name = "mock"

    def is_configured(self) -> bool:
        return True

    def generate(self, prompt: str, *, allow_external: bool = False) -> str:
        del allow_external
        first_line = prompt.strip().splitlines()[0] if prompt.strip() else ""
        return f"[MOCK_LOCAL_OUTPUT] {first_line[:120]}"
