"""End-to-end demo (docs/one-day-build.md demo script). Run: py -m sentinel.demo [--live]

Offline by default: a scripted model and a fake tracker, so it needs no accounts.
--live-tracker keeps the scripted model but writes to the real sandbox repo.
--live uses GitHub Models and the sandbox repo from .env and config.
"""
import json
import shutil
import sys
from pathlib import Path

import yaml

from sentinel.executor import Executor
from sentinel.guardrails.audit import AuditLog
from sentinel.guardrails.killswitch import ActionBlocked
from sentinel.guardrails.masking import mask
from sentinel.llm.fake import FakeLLM
from sentinel.owner import Owner
from sentinel.queue import Queue
from sentinel.runtime import Pipeline, build_llm
from sentinel.sources.simulated import SimulatedFeed
from sentinel.trackers.fake import FakeTracker

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "synthetic"


def scripted_model(prompt: str) -> str:
    """Offline stand-in for the model. It reads only what the prompt contains."""
    p = prompt.lower()
    if "most comparable in effort" in p:
        return json.dumps({"comparable_ids": ["SP1-03", "SP1-04", "SP2-01"]})
    if "automation test failed" in p:
        return json.dumps({"title": "Login returns a server error", "severity": "major"})
    quote = "single sign-on" if "single sign-on" in p else "saved cards at checkout"
    if "user stories" in p:
        return json.dumps({"stories": [{
            "title": "Single sign-on for company accounts" if "single sign-on" in p else "Pay with a saved card",
            "given": [{"text": "a customer with a company account", "quote": ""}],
            "when": [{"text": "they choose to sign in with it", "quote": quote}],
            "then": [{"text": "they are signed in without a separate password", "quote": quote}],
            "open_questions": ["Which identity provider does the client use?"]}]})
    clause = "C-03" if "single sign-on" in p else "C-06"
    return json.dumps({"classification": "new_scope", "baseline_refs": [clause], "confidence": 0.9})


def run_demo(workdir, live=False, live_tracker=False, out=print) -> dict:
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    cfg_dir = work / "projects"
    cfg_dir.mkdir(exist_ok=True)
    shutil.copy(ROOT / "config" / "projects" / "demo.yaml", cfg_dir / "demo.yaml")
    audit = AuditLog(work / "audit.jsonl", prompt_version="demo-1", model="github-models" if live else "scripted")
    (work / "queue.json").unlink(missing_ok=True)  # a demo run starts with an empty approval queue
    queue = Queue(work / "queue.json")
    if live:
        from sentinel.env import make_tracker, paths
        from sentinel.llm.github_models import GitHubModelsLLM
        paths()
        real, tracker = GitHubModelsLLM(), make_tracker("demo")
    elif live_tracker:  # scripted model, real sandbox tracker
        from sentinel.env import make_tracker, paths
        paths()
        real, tracker = FakeLLM(reply_fn=scripted_model), make_tracker("demo")
    else:
        real, tracker = FakeLLM(reply_fn=scripted_model), FakeTracker()
    llm = build_llm(real, "demo", "demo-run", audit, cfg_dir)
    pipe = Pipeline(llm, "demo", audit, queue, DATA, cfg_dir, evidence_dir=work / "evidence")
    owner = Owner(queue, Executor(tracker, audit, cfg_dir), "demo")
    s = {"tracker": tracker}

    out("1. Chat thread with a name and an email, and its masked version")
    raw = next(m for m in SimulatedFeed(DATA / "threads.json").messages() if m["thread_id"] == "T-021")
    out(f"   raw   : {raw['text']}\n   masked: {mask(raw['text'])}")
    s["masked_has_no_pii"] = "@example.com" not in mask(raw["text"]) and "Priya" not in mask(raw["text"])

    out("2. Single sign-on request becomes a new-scope finding citing its SOW clause")
    thread = [m for m in SimulatedFeed(DATA / "threads.json").messages() if m["thread_id"] == "T-021"]
    res = pipe.process_thread(thread)
    s["sso_finding"] = res["verified"]
    f = res["verified"]
    out(f"   {f['classification']} cites {f['baseline_refs']} confidence {f['confidence']} "
        f"impact {f['impact_days']['value']} days from {f['impact_days']['inputs']}")

    out("3. Owner approves the story: one labelled issue appears")
    item = next(i for i in queue.pending() if i["kind"] == "story")
    s["story_result"] = owner.approve(item["item_id"], approver="domain-owner")
    out(f"   {s['story_result'].status}: {s['story_result'].issue_id}")

    out("4. A failed automation run becomes a bug with screenshot and log. Owner approves it")
    run = json.loads((DATA / "runs" / "R-001.json").read_text(encoding="utf-8"))
    pipe.process_run(run)
    bug_item = next(i for i in queue.pending() if i["kind"] == "bug")
    s["bug_result"] = owner.approve(bug_item["item_id"], approver="domain-owner")
    out(f"   {s['bug_result'].status}: {s['bug_result'].issue_id}")

    out("5. The same bug approved again: no second issue")
    pipe.process_run(run)
    s["bug_again_result"] = owner.approve(next(i for i in queue.pending() if i["kind"] == "bug")["item_id"], approver="domain-owner")
    out(f"   {s['bug_again_result'].status}: existing item {s['bug_again_result'].issue_id}")

    out("6. Kill switch on: the next action is blocked")
    pipe.process_run(json.loads((DATA / "runs" / "R-002.json").read_text(encoding="utf-8")))
    path = cfg_dir / "demo.yaml"
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    path.write_text(yaml.safe_dump({**cfg, "kill_switch": True}), encoding="utf-8")
    try:
        owner.approve(next(i for i in queue.pending() if i["kind"] == "bug")["item_id"], approver="domain-owner")
        s["kill_switch_blocked"] = False
    except ActionBlocked as e:
        s["kill_switch_blocked"] = True
        out(f"   blocked: {e}")
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    out("7. Audit trail for the story issue")
    entries = [json.loads(x) for x in (work / "audit.jsonl").read_text(encoding="utf-8").splitlines()]
    src = next(e for e in entries if e["action"] == "created" and e["output"].startswith("Single sign-on"))
    s["trace"] = [e for e in entries if e.get("draft_id") == src["draft_id"] or e.get("input") in (src["input"][0], src["input"])]
    for e in s["trace"]:
        out(f"   {e['ts'][11:19]} {e['spec']} {e['action']}")
    out(f"   calls this run: {llm.calls}, tokens: {llm.tokens}")
    return s


if __name__ == "__main__":
    run_demo(ROOT / "audit" / "demo", live="--live" in sys.argv, live_tracker="--live-tracker" in sys.argv)
