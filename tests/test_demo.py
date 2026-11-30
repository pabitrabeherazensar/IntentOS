import json

from conftest import read_audit
from sentinel.demo import run_demo
from sentinel.guardrails.audit import AuditLog


def test_demo_runs_end_to_end_offline(tmp_path):
    s = run_demo(tmp_path)
    assert s["masked_has_no_pii"]
    assert s["sso_finding"]["classification"] == "new_scope" and "C-03" in s["sso_finding"]["baseline_refs"]
    assert s["story_result"].status == "created"
    assert s["bug_result"].status == "created"
    assert s["bug_again_result"].status == "duplicate"
    assert s["kill_switch_blocked"] is True
    assert len(s["tracker"].issues) == 2  # one story, one bug, no duplicate
    assert all("AI-generated" in i["labels"] for i in s["tracker"].issues)


def test_demo_audit_traces_an_issue_back_to_its_source(tmp_path):
    s = run_demo(tmp_path)
    entries = read_audit(AuditLog(tmp_path / "audit.jsonl"))
    created = [e for e in entries if e["action"] == "created" and e["output"].startswith("Single sign-on")]
    assert created and created[0]["input"][0].startswith("sim://")
    assert any(e["action"] == "approved" and e["draft_id"] == created[0]["draft_id"] for e in entries)
    assert any(e["action"] == "classified" and e["input"] == created[0]["input"][0] for e in entries)
    assert s["trace"]


def test_demo_is_repeatable_in_the_same_folder(tmp_path):
    run_demo(tmp_path)
    s = run_demo(tmp_path)  # stale queue items from the first run must not leak into the second
    assert s["story_result"].issue_id == "ISSUE-1" and s["bug_result"].issue_id == "ISSUE-2"
    assert s["bug_again_result"].status == "duplicate"
