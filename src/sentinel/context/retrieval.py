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
        corpus = [_tok(f"{c['title']} {c['text']}") for c in baseline.clauses.values()]
        self._bm25 = BM25Okapi(corpus) if corpus else None  # a new project may have no clauses yet

    def top_k(self, query: str, k: int = 3) -> list[dict]:
        if self._bm25 is None:
            return []  # nothing in the baseline matches, so the caller raises an open question (EVD-7)
        scores = self._bm25.get_scores(_tok(query))
        ranked = sorted(zip(self._ids, scores), key=lambda p: -p[1])[:k]
        return [self.baseline.get(i) for i, s in ranked if s > 0]
