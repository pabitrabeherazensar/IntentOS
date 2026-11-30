import json

import pytest

from conftest import ROOT, read_audit
from sentinel.agents.story_bug import StoryBugAgent
from sentinel.context.baseline import Baseline
from sentinel.guardrails.schema_check import validate
from sentinel.llm.fake import FakeLLM

RUNS = ROOT / "data" / "synthetic" / "runs"


def run(rid):
    return json.loads((RUNS / f"{rid}.json").read_text(encoding="utf-8"))


@pytest.fixture
def agent(tmp_path, audit):
    base = Baseline.load(ROOT / "data" / "synthetic" / "sow.json")
    llm = FakeLLM(replies=[json.dumps({"title": "Login fails with server error", "severity": "major"})])
    a = StoryBugAgent(llm, base, project_id="demo", audit=audit, evidence_dir=tmp_path / "evidence")
    a.fake = llm
    return a


def test_spec07_failed_run_becomes_bug_draft(agent):
    d = agent.bug_from_run(run("R-001"))
    validate(d, "draft.v1.json")
    assert d["kind"] == "bug" and d["severity"] == "major" and d["approval"]["status"] == "pending"
    assert d["actual"] and d["environment"] == "chrome-latest, staging, data set A"
    assert d["spec_ref"] == "S-05" and "automation-found" in d["labels"] and "AI-generated" in d["labels"]


def test_spec07_bug_has_screenshot_and_log_evidence(agent):
    d = agent.bug_from_run(run("R-001"))
    assert any(e.endswith("R-001.png") for e in d["evidence"])
    log = [e for e in d["evidence"] if e.endswith(".log")]
    assert log
    text = open(log[0], encoding="utf-8").read()
    assert "@example.com" not in text and "<EMAIL>" in text  # masked before attach (FMT-8)
    assert d["source_refs"] == ["run://R-001#step3"]


def test_spec07_bug_given_when_then_come_from_the_steps(agent):
    r = run("R-002")
    d = agent.bug_from_run(r)
    fs = r["failed_step"]
    assert d["given"] == r["steps"][: fs - 1]
    assert d["when"] == [r["steps"][fs - 1]]
    assert d["then"] == [r["expected"]] and d["actual"] == r["actual"]


def test_spec07_missing_spec_ref_is_flagged_as_possible_missing_story(agent):
    d = agent.bug_from_run(run("R-008"))
    assert d["spec_ref"] is None
    assert any("possible missing story" in q.lower() for q in d["open_questions"])


def test_spec07_passed_run_creates_no_bug(agent):
    assert agent.bug_from_run(run("R-009")) is None
    assert agent.fake.n == 0


def test_spec07_model_cannot_change_evidence_or_steps(agent):
    d = agent.bug_from_run(run("R-003"))
    assert d["when"] == ["Click Pay now"] and d["then"] == ["Payment succeeds and the confirmation page opens"]


def test_spec07_invalid_severity_is_rejected_after_retry(tmp_path, audit):
    base = Baseline.load(ROOT / "data" / "synthetic" / "sow.json")
    bad = json.dumps({"title": "x y z", "severity": "catastrophic"})
    a = StoryBugAgent(FakeLLM(replies=[bad, bad]), base, "demo", audit=audit, evidence_dir=tmp_path)
    assert a.bug_from_run(run("R-001")) is None
    assert read_audit(audit)[-1]["action"] == "no_draft"


def test_spec07_first_step_failure_still_has_a_given(agent):
    r = run("R-001")
    r.update(failed_step=1)
    assert agent.bug_from_run(r)["given"]
