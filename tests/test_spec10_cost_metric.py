import json

import pytest

from conftest import ROOT, make_draft, read_audit
from sentinel.executor import Executor
from sentinel.llm.fake import FakeLLM
from sentinel.owner import Owner
from sentinel.queue import Queue
from sentinel.runtime import Pipeline, build_llm
from test_orchestrator import model, thread

DATA = ROOT / "data" / "synthetic"


@pytest.fixture
def wired(tmp_path, write_cfg, cfg_dir, audit, tracker):
    write_cfg()
    llm = build_llm(FakeLLM(reply_fn=model), "demo", "r1", audit, cfg_dir)
    q = Queue(tmp_path / "q.json")
    pipe = Pipeline(llm, "demo", audit, q, DATA, cfg_dir, evidence_dir=tmp_path / "ev")
    owner = Owner(q, Executor(tracker, audit, config_dir=cfg_dir), "demo")
    return pipe, owner, q, audit


def costs(audit):
    return [e for e in read_audit(audit) if e["action"] == "cost_recorded"]


def test_spec10_queue_items_carry_the_calls_used_to_produce_them(wired):
    pipe, owner, q, _ = wired
    pipe.process_thread(thread("T-022"))
    assert q.pending()[0]["calls"] == 3  # classify, comparables, story
    pipe.process_run(json.loads((DATA / "runs" / "R-001.json").read_text(encoding="utf-8")))
    assert [i["calls"] for i in q.pending() if i["kind"] == "bug"] == [1]


def test_spec10_calls_per_approved_story_and_bug_are_recorded(wired):
    pipe, owner, q, audit = wired
    pipe.process_thread(thread("T-022"))
    pipe.process_run(json.loads((DATA / "runs" / "R-001.json").read_text(encoding="utf-8")))
    for i in q.pending():
        owner.approve(i["item_id"], approver="owner")
    got = {(c["kind"], c["calls"]) for c in costs(audit)}
    assert got == {("story", 3), ("bug", 1)}
    assert all(c["spec"] == "SPEC-10" for c in costs(audit))


def test_spec10_rejected_and_duplicate_items_record_no_cost(wired):
    pipe, owner, q, audit = wired
    run = json.loads((DATA / "runs" / "R-001.json").read_text(encoding="utf-8"))
    pipe.process_run(run)
    pipe.process_run(run)
    first, second = [i["item_id"] for i in q.pending()]
    owner.approve(first, approver="owner")
    owner.approve(second, approver="owner")  # duplicate
    assert len(costs(audit)) == 1
