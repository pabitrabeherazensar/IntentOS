import json

from conftest import ROOT
from sentinel.eval import run_eval
from sentinel.llm.fake import FakeLLM

LABELS = {x["thread_id"]: x for x in json.loads(
    (ROOT / "data" / "synthetic" / "labels.json").read_text(encoding="utf-8"))["labels"]}


def oracle(prompt: str) -> str:
    """A fake that cheats by recognising each thread, to test the metrics only."""
    for tid, text in TEXT.items():
        if text in prompt.split("Request (masked):")[-1]:
            lab = LABELS[tid]
            refs = [lab["clause"]] if lab["clause"] else []
            out = {"classification": lab["label"], "baseline_refs": refs, "confidence": 0.9}
            if not refs:
                out["open_question"] = "No clause covers this."
            return json.dumps(out)
    raise AssertionError("unknown prompt")


from sentinel.sources.simulated import SimulatedFeed  # noqa: E402

TEXT = {}
for m in SimulatedFeed(ROOT / "data" / "synthetic" / "threads.json").messages():
    TEXT.setdefault(m["thread_id"], m["text"].split(" (")[0][-25:])  # tail of the first sentence, safe from NER over-masking


def test_eval_reports_accuracy_per_class_and_split(tmp_path):
    r = run_eval(FakeLLM(reply_fn=oracle), tmp_path / "audit.jsonl", cfg_max_calls=100, measured=True)
    assert r["total"] == 30 and r["accuracy"] == 1.0
    assert set(r["per_class"]) == {"in_scope", "clarification", "new_scope"}
    assert r["heldout"]["n"] == 10 and r["dev"]["n"] == 20


def test_eval_counts_wrong_answers(tmp_path):
    bad = lambda p: json.dumps({"classification": "in_scope", "baseline_refs": ["C-01"], "confidence": 0.9})
    r = run_eval(FakeLLM(reply_fn=bad), tmp_path / "audit.jsonl", cfg_max_calls=100, measured=True)
    assert abs(r["accuracy"] - 10 / 30) < 1e-9


def test_eval_stops_at_budget_cap_and_says_so(tmp_path):
    r = run_eval(FakeLLM(reply_fn=oracle), tmp_path / "audit.jsonl", cfg_max_calls=5, measured=True)
    assert r["paused"] and r["total"] == 5
