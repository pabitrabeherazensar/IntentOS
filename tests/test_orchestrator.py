import json

import pytest

from conftest import ROOT, make_draft, read_audit
from sentinel.runtime import Pipeline, build_llm
from sentinel.queue import Queue
from sentinel.llm.fake import FakeLLM
from sentinel.sources.simulated import SimulatedFeed

DATA = ROOT / "data" / "synthetic"


def model(prompt: str) -> str:
    p = prompt.lower()
    if "most comparable in effort" in p:
        return json.dumps({"comparable_ids": ["SP1-03", "SP1-04"]})
    if "user stories" in p:
        return json.dumps({"stories": [{
            "title": "Customer pays with a saved card at checkout",
            "given": [{"text": "a logged-in customer has a saved card", "quote": ""}],
            "when": [{"text": "they choose the saved card", "quote": "saved cards at checkout"}],
            "then": [{"text": "payment is taken with it", "quote": "saved cards at checkout"}],
            "open_questions": []}]})
    if "automation test failed" in p:
        return json.dumps({"title": "Login returns server error", "severity": "major"})
    if "saved cards" in p:
        return json.dumps({"classification": "new_scope", "baseline_refs": ["C-06"], "confidence": 0.9})
    return json.dumps({"classification": "in_scope", "baseline_refs": ["C-01"], "confidence": 0.4})


@pytest.fixture
def pipe(tmp_path, write_cfg, cfg_dir, audit):
    write_cfg()
    llm = build_llm(FakeLLM(reply_fn=model), project="demo", run_id="r1", audit=audit, config_dir=cfg_dir)
    q = Queue(tmp_path / "queue.json")
    return Pipeline(llm=llm, project="demo", audit=audit, queue=q, data_dir=DATA, config_dir=cfg_dir,
                    evidence_dir=tmp_path / "evidence"), q


def thread(tid):
    rows = [m for m in SimulatedFeed(DATA / "threads.json").messages() if m["thread_id"] == tid]
    return rows


def test_thread_becomes_verified_finding_with_impact_and_story(pipe):
    p, q = pipe
    out = p.process_thread(thread("T-022"))
    assert out["verified"]["verifier"]["verdict"] == "pass"
    assert out["verified"]["impact_days"]["value"] == 2.5
    assert len(out["drafts"]) == 1
    pending = q.pending()
    assert len(pending) == 1 and pending[0]["draft"]["kind"] == "story" and pending[0]["status"] == "pending"


def test_low_confidence_finding_never_reaches_the_queue(pipe, audit):
    p, q = pipe
    p.process_thread(thread("T-001"))
    assert q.pending() == []
    assert any(e["action"] == "rejected" and e["spec"] == "SPEC-02" for e in read_audit(audit))


def test_pipeline_masks_before_the_model(pipe):
    p, _ = pipe
    p.process_thread(thread("T-022"))
    fake = p.llm.llm._llm  # BudgetedLLM -> MaskedLLM -> FakeLLM
    assert fake.prompts and not any("@example.com" in x or "Priya" in x for x in fake.prompts)


def test_failed_run_becomes_pending_bug_and_passed_run_nothing(pipe):
    p, q = pipe
    run = json.loads((DATA / "runs" / "R-001.json").read_text(encoding="utf-8"))
    assert p.process_run(run) is not None
    assert p.process_run(json.loads((DATA / "runs" / "R-009.json").read_text(encoding="utf-8"))) is None
    assert [i["draft"]["kind"] for i in q.pending()] == ["bug"]


def test_queue_status_changes_and_expiry(tmp_path):
    q = Queue(tmp_path / "q.json")
    q.add({"item_id": "I-1", "draft": make_draft(), "created_at": "2020-01-01T00:00:00+00:00"})
    assert q.pending(expiry_days=7) == []  # expired
    q.add({"item_id": "I-2", "draft": make_draft(), "created_at": "2999-01-01T00:00:00+00:00"})
    q.mark("I-2", "approved", result="ISSUE-1")
    assert q.get("I-2")["status"] == "approved" and q.get("I-2")["result"] == "ISSUE-1"
