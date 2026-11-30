"""Scope-drift agent (SPEC-03): classify one masked request against retrieved SOW clauses."""
import itertools
import json
from datetime import datetime, timezone

from sentinel.context.retrieval import Retriever
from sentinel.guardrails.schema_check import SchemaError, validate

_ids = itertools.count(1)

PROMPT = """You compare a project request with the contracted SOW clauses below.
Reply with JSON only, no prose, exactly these fields:
{{"classification": "in_scope" | "clarification" | "new_scope",
  "baseline_refs": [clause ids you compared with],
  "confidence": number between 0 and 1,
  "open_question": string, only if no clause applies}}
Use only the clauses shown. Never invent a requirement.

SOW clauses:
{clauses}

Request (masked):
{request}
"""


class FindingRejected(Exception):
    pass


class ScopeDriftAgent:
    def __init__(self, llm, baseline, project_id, audit=None, top_k=3):
        self.llm, self.baseline, self.project_id = llm, baseline, project_id
        self.audit, self.top_k = audit, top_k
        self.retriever = Retriever(baseline)

    def _log(self, **f):
        if self.audit:
            self.audit.append(spec="SPEC-03", project=self.project_id, **f)

    def _ask(self, prompt):
        last = None
        for _ in range(2):  # one retry, then reject (AGT-1, CST-7)
            raw = self.llm.complete(prompt)
            raw = getattr(raw, "text", raw)  # BudgetedLLM returns str, bare clients LLMResult
            try:
                out = json.loads(raw)
                validate(out, "model-classification.v1.json")
                return out
            except (json.JSONDecodeError, SchemaError) as e:
                last = e
        raise FindingRejected(f"invalid model output after retry: {last}")

    def run(self, masked_text: str, source_ref: str) -> dict:
        clauses = self.retriever.top_k(masked_text, self.top_k)
        prompt = PROMPT.format(
            clauses="\n".join(f"{c['id']} ({c['kind']}): {c['title']}. {c['text']}" for c in clauses),
            request=masked_text)
        try:
            out = self._ask(prompt)
        except FindingRejected as e:
            self._log(action="rejected", input=source_ref, reason=str(e))
            raise
        finding = {
            "schema_version": "1.0", "finding_id": f"F-{next(_ids):04d}", "project_id": self.project_id,
            "type": "scope_drift", "source_ref": source_ref, "baseline_refs": out["baseline_refs"],
            "classification": out["classification"], "confidence": out["confidence"],
            "evidence": [f"request: {masked_text}"] + [f"{r}: {self.baseline.get(r)['text']}"
                                                       for r in out["baseline_refs"] if r in self.baseline.ids],
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        if out.get("open_question"):
            finding["open_question"] = out["open_question"]
        validate(finding, "finding.v1.json")
        self._log(action="classified", input=source_ref, output=finding)
        return finding
