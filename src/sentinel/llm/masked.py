"""Every model call goes through mask() (SPEC-01). No path may send raw text."""
from sentinel.guardrails.masking import mask
from sentinel.llm.base import LLMResult


class MaskedLLM:
    def __init__(self, llm):
        self._llm = llm

    def complete(self, prompt: str) -> LLMResult:
        return self._llm.complete(mask(prompt))
