from dataclasses import dataclass
from typing import Protocol


class RateLimitError(Exception):
    pass


@dataclass
class LLMResult:
    text: str
    tokens: int


class LLMClient(Protocol):
    def complete(self, prompt: str) -> LLMResult: ...
