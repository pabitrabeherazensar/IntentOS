"""Evaluation on the labelled request set. Run live: py -m sentinel.eval --live

Figures are 'Measured' only when run against a real model. Offline runs are labelled 'Not measured'.
"""
import json
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import yaml

from sentinel.agents.scope_drift import FindingRejected, ScopeDriftAgent
from sentinel.context.baseline import Baseline
from sentinel.guardrails.audit import AuditLog
from sentinel.guardrails.budget import BudgetedLLM, RunPaused
from sentinel.guardrails.masking import mask
from sentinel.llm.masked import MaskedLLM
from sentinel.sources.simulated import SimulatedFeed

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "synthetic"


def _rate(rows):
    n = len(rows)
    return {"n": n, "correct": sum(r["ok"] for r in rows), "accuracy": (sum(r["ok"] for r in rows) / n) if n else None}


def run_eval(real_llm, audit_path, cfg_max_calls=50, measured=False) -> dict:
    audit = AuditLog(audit_path)
    cfg = Path(tempfile.mkdtemp()) / "demo.yaml"
    cfg.write_text(yaml.safe_dump({"project": "demo", "kill_switch": False,
                                   "budget": {"max_calls": cfg_max_calls, "max_tokens": 10**9},
                                   "thresholds": {"confidence": 0.7, "approval_expiry_days": 7},
                                   "max_revision_rounds": 2}), encoding="utf-8")
    llm = BudgetedLLM(MaskedLLM(real_llm), "demo", "eval", audit, cfg.parent)
    base = Baseline.load(DATA / "sow.json")
    agent = ScopeDriftAgent(llm, base, "demo", audit)
    labels = json.loads((DATA / "labels.json").read_text(encoding="utf-8"))["labels"]
    threads = defaultdict(list)
    for m in SimulatedFeed(DATA / "threads.json").messages():
        threads[m["thread_id"]].append(m)
    rows, paused = [], False
    for lab in labels:
        msgs = threads[lab["thread_id"]]
        text = "\n".join(mask(m["text"]) for m in msgs)
        try:
            f = agent.run(text, msgs[0]["link"])
            got, refs = f["classification"], f["baseline_refs"]
        except FindingRejected:
            got, refs = "rejected", []
        except RunPaused:
            paused = True
            break
        cite_ok = (lab["clause"] in refs) if lab["clause"] else True
        rows.append({"thread_id": lab["thread_id"], "label": lab["label"], "split": lab["split"],
                     "got": got, "ok": got == lab["label"], "cite_ok": cite_ok})
    per_class = {c: _rate([r for r in rows if r["label"] == c]) for c in ("in_scope", "clarification", "new_scope")}
    return {"measured": measured, "total": len(rows), "paused": paused, **_rate(rows),
            "per_class": per_class, "dev": _rate([r for r in rows if r["split"] == "dev"]),
            "heldout": _rate([r for r in rows if r["split"] == "heldout"]),
            "citation_accuracy": (sum(r["cite_ok"] for r in rows) / len(rows)) if rows else None,
            "calls": llm.calls, "tokens": llm.tokens, "rows": rows}


def write_report(r: dict, path, model: str) -> None:
    tag = "Measured" if r["measured"] else "Not measured (offline model)"
    pct = lambda x: "n/a" if x is None else f"{x:.0%}"
    lines = [f"# Evaluation results ({tag})", "", f"Model: {model}. Set: 30 synthetic requests (EXC-2: not 120).",
             f"Requests scored: {r['total']}" + (" (stopped at the budget cap)" if r["paused"] else ""), "",
             f"- Overall classification accuracy: {pct(r['accuracy'])} ({r['correct']}/{r['n']})",
             f"- Dev set: {pct(r['dev']['accuracy'])} ({r['dev']['n']}). Held-out: {pct(r['heldout']['accuracy'])} ({r['heldout']['n']})",
             f"- Citation of the expected clause: {pct(r['citation_accuracy'])}",
             f"- Model calls: {r['calls']}, tokens: {r['tokens']}", "", "| Class | n | accuracy |", "|---|---|---|"]
    lines += [f"| {c} | {v['n']} | {pct(v['accuracy'])} |" for c, v in r["per_class"].items()]
    lines += ["", "| Thread | Label | Got | Correct |", "|---|---|---|---|"]
    lines += [f"| {x['thread_id']} | {x['label']} | {x['got']} | {'yes' if x['ok'] else 'no'} |" for x in r["rows"]]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    from sentinel.env import paths
    paths()
    if "--live" not in sys.argv:
        sys.exit("Run with --live (needs GITHUB_MODELS_TOKEN in .env). Offline numbers would mean nothing.")
    from sentinel.llm.github_models import GitHubModelsLLM
    llm = GitHubModelsLLM()
    res = run_eval(llm, ROOT / "audit" / "eval-audit.jsonl", measured=True)
    write_report(res, ROOT / "docs" / "eval-results.md", llm.model)
    print(f"accuracy {res['accuracy']:.0%} on {res['total']} requests; report in docs/eval-results.md")
