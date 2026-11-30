"""Shared agent helper: ask for JSON, validate, retry once, then reject (AGT-1, AGT-4, CST-7)."""
import json

from sentinel.guardrails.schema_check import SchemaError, validate


class ModelOutputInvalid(Exception):
    pass


def ask_json(llm, prompt: str, schema_name: str, attempts: int = 2) -> dict:
    last = None
    for _ in range(attempts):
        raw = llm.complete(prompt)
        raw = getattr(raw, "text", raw)  # BudgetedLLM returns str, bare clients LLMResult
        try:
            out = json.loads(raw)
            validate(out, schema_name)
            return out
        except (json.JSONDecodeError, SchemaError) as e:
            last = e
    raise ModelOutputInvalid(f"invalid model output after retry: {last}")
