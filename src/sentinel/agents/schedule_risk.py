"""Schedule-risk agent (SPEC-04). The model picks comparable items; code computes the days."""
import copy
import json
import statistics
from pathlib import Path

from sentinel.agents.common import ModelOutputInvalid, ask_json

METHOD = "median_cycle_days"

PROMPT = """Pick the 1 to 5 past sprint items most comparable in effort to this new request.
Reply with JSON only: {{"comparable_ids": ["SP1-01", ...]}} using ids from the list.

Request (masked): {request}

Past items:
{items}
"""


def load_items(path) -> dict[str, dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {i["id"]: i for s in data["sprints"] for i in s["items"]}


def compute_days(inputs: list[str], items: dict[str, dict]) -> float | None:
    if not inputs or any(i not in items for i in inputs):
        return None
    return statistics.median(items[i]["cycle_days"] for i in inputs)


def recompute_matches(impact: dict, items: dict[str, dict]) -> bool:
    days = compute_days(impact["inputs"], items)
    return impact["method"] == METHOD and days is not None and abs(days - impact["value"]) < 1e-9


class ScheduleRiskAgent:
    def __init__(self, llm, items: dict[str, dict], audit=None):
        self.llm, self.items, self.audit = llm, items, audit

    def estimate(self, finding: dict) -> dict:
        if finding.get("classification") != "new_scope":
            return finding
        request = next((e for e in finding["evidence"] if e.startswith("request:")), "")
        listing = "\n".join(f"{i['id']}: {i['title']} ({i['area']}, {i['cycle_days']} days)" for i in self.items.values())
        try:
            ids = ask_json(self.llm, PROMPT.format(request=request, items=listing),
                           "model-comparables.v1.json")["comparable_ids"]
        except ModelOutputInvalid:
            return finding
        days = compute_days(ids, self.items)
        if days is None:  # the model named an item that does not exist: no estimate (EVD-5)
            return finding
        out = copy.deepcopy(finding)
        out["impact_days"] = {"value": days, "method": METHOD, "inputs": ids}
        if self.audit:
            self.audit.append(spec="SPEC-04", action="estimated", input=finding["finding_id"], output=out["impact_days"])
        return out
