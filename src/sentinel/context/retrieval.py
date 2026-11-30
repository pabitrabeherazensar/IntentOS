"""BM25 retrieval over baseline clauses. Prompts get only the top few (CST-6)."""
import re

from rank_bm25 import BM25Okapi

from sentinel.context.baseline import Baseline

_TOKEN = re.compile(r"[a-z0-9]+")
_STOP = {"the", "a", "an", "to", "of", "and", "or", "in", "is", "are", "for", "we", "they", "with", "on", "at", "by", "be", "can", "should", "that", "this"}


def _tok(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in _STOP]


class Retriever:
    def __init__(self, baseline: Baseline):
        self.baseline = baseline
        self._ids = list(baseline.clauses)
        self._bm25 = BM25Okapi([_tok(f"{c['title']} {c['text']}") for c in baseline.clauses.values()])

    def top_k(self, query: str, k: int = 3) -> list[dict]:
        scores = self._bm25.get_scores(_tok(query))
        ranked = sorted(zip(self._ids, scores), key=lambda p: -p[1])[:k]
        return [self.baseline.get(i) for i, s in ranked if s > 0]
