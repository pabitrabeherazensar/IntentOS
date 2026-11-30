"""GitHub Models client (free tier, EXC-1). Token comes from the environment only (DAT-7)."""
import os

import requests

import sentinel.net  # noqa: F401  (OS certificate store)
from sentinel.llm.base import LLMResult, RateLimitError

URL = "https://models.github.ai/inference/chat/completions"


class GitHubModelsLLM:
    def __init__(self, token=None, model="openai/gpt-4o-mini", session=None):
        self._token = token or os.environ["GITHUB_MODELS_TOKEN"]
        self.model = model
        self._s = session or requests

    def __repr__(self):
        return f"GitHubModelsLLM(model={self.model!r})"

    def complete(self, prompt: str) -> LLMResult:
        r = self._s.post(URL, headers={"Authorization": f"Bearer {self._token}",
                                       "Accept": "application/vnd.github+json"},
                         json={"model": self.model, "temperature": 0,
                               "messages": [{"role": "user", "content": prompt}]}, timeout=60)
        if r.status_code == 429:
            raise RateLimitError("GitHub Models rate limit")
        if r.status_code != 200:
            raise RuntimeError(f"GitHub Models error {r.status_code}")
        if "json" not in r.headers.get("content-type", ""):
            raise RuntimeError("GitHub Models returned a non-JSON reply (a network proxy may be blocking models.github.ai)")
        d = r.json()
        return LLMResult(d["choices"][0]["message"]["content"], d.get("usage", {}).get("total_tokens", 0))
