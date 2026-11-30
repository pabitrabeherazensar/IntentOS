import pytest

from conftest import make_draft, read_audit
from sentinel.executor import Executor
from sentinel.guardrails.killswitch import ActionBlocked
from sentinel.owner import Owner
from sentinel.queue import Queue


@pytest.fixture
def setup(tmp_path, write_cfg, cfg_dir, audit, tracker):
    write_cfg()
    q = Queue(tmp_path / "q.json")
    d = make_draft(status="pending", approver=None, at=None)
    q.add({"item_id": "I-0001", "kind": "story", "finding": None, "draft": d})
    owner = Owner(q, Executor(tracker, audit, config_dir=cfg_dir), project="demo")
    return owner, q, tracker, d


def test_card_approve_creates_issue_and_marks_item(setup):
    owner, q, tracker, _ = setup
    r = owner.approve("I-0001", approver="owner")
    assert r.status == "created" and len(tracker.issues) == 1
    assert q.get("I-0001")["status"] == "approved" and q.get("I-0001")["result"] == "ISSUE-1"


def test_card_edit_then_approve_marks_edited(setup, audit):
    owner, q, tracker, _ = setup
    owner.approve("I-0001", approver="owner", edits={"title": "Single sign-on for staff"})
    assert tracker.issues[0]["title"] == "Single sign-on for staff"
    assert any(e["action"] == "approved" and e["decision"]["status"] == "edited" for e in read_audit(audit))


def test_card_reject_creates_nothing(setup):
    owner, q, tracker, _ = setup
    owner.reject("I-0001", approver="owner")
    assert tracker.issues == [] and q.get("I-0001")["status"] == "rejected"


def test_card_approve_again_shows_existing_item(setup, tmp_path):
    owner, q, tracker, d = setup
    owner.approve("I-0001", approver="owner")
    q.add({"item_id": "I-0002", "kind": "story", "finding": None, "draft": {**d, "draft_id": "D-0002"}})
    r = owner.approve("I-0002", approver="owner")
    assert r.status == "duplicate" and r.issue_id == "ISSUE-1" and len(tracker.issues) == 1
    assert q.get("I-0002")["status"] == "duplicate"


def test_card_blocked_by_kill_switch_leaves_item_pending(setup, write_cfg):
    owner, q, tracker, _ = setup
    write_cfg(kill_switch=True)
    with pytest.raises(ActionBlocked):
        owner.approve("I-0001", approver="owner")
    assert q.get("I-0001")["status"] == "pending" and tracker.issues == []


def test_streamlit_card_renders_without_error(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("SENTINEL_QUEUE", str(tmp_path / "q.json"))
    monkeypatch.setenv("SENTINEL_AUDIT", str(tmp_path / "a.jsonl"))
    monkeypatch.setenv("SENTINEL_TRACKER", "fake")
    from conftest import ROOT
    at = AppTest.from_file(str(ROOT / "app" / "card.py"), default_timeout=30).run()
    assert not at.exception
