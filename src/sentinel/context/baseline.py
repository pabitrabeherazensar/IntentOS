"""Baseline loader: the contracted SOW clauses (and backlog) the agents compare against."""
import json
from pathlib import Path


class Baseline:
    def __init__(self, clauses: list[dict]):
        self.clauses = {c["id"]: c for c in clauses}

    @classmethod
    def load(cls, path) -> "Baseline":
        return cls(json.loads(Path(path).read_text(encoding="utf-8"))["clauses"])

    @property
    def ids(self) -> set[str]:
        return set(self.clauses)

    def get(self, clause_id: str) -> dict:
        return self.clauses[clause_id]
