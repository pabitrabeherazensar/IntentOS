from sentinel.llm.base import LLMResult, RateLimitError


class FakeLLM:
    """Scripted replies; raise_rate_limit_on holds 1-based call numbers that rate-limit."""

    def __init__(self, replies=("ok",), tokens_per_call=10, raise_rate_limit_on=()):
        self.replies = list(replies)
        self.tokens_per_call = tokens_per_call
        self.raise_on = set(raise_rate_limit_on)
        self.n = 0
        self.prompts: list[str] = []

    def complete(self, prompt: str) -> LLMResult:
        self.n += 1
        self.prompts.append(prompt)
        if self.n in self.raise_on:
            raise RateLimitError("fake rate limit")
        return LLMResult(self.replies[(self.n - 1) % len(self.replies)], self.tokens_per_call)
