import pytest

from conftest import ROOT, make_draft, read_audit
from sentinel.executor import Executor, WriteBlocked


@pytest.fixture
def ex(write_cfg, cfg_dir, audit, tracker):
    write_cfg()
    return Executor(tracker=tracker, audit=audit, config_dir=cfg_dir)


def test_spec06_unapproved_draft_is_not_written(ex, tracker):
    with pytest.raises(WriteBlocked):
        ex.create(make_draft(status="pending", approver=None, at=None), project="demo")
    assert tracker.issues == []


@pytest.mark.parametrize("d", [
    make_draft(status="pending", approver=None, at=None),
    make_draft(status="rejected"),
    make_draft(status="approved", approver=None),
    make_draft(status="edited", at=None),
])
def test_spec06_pending_and_rejected_are_both_blocked(ex, tracker, d):
    with pytest.raises(WriteBlocked):
        ex.create(d, project="demo")
    assert tracker.issues == []


def test_spec06_blocked_attempt_is_logged(ex, audit):
    with pytest.raises(WriteBlocked):
        ex.create(make_draft(status="pending", approver=None, at=None), project="demo")
    e = read_audit(audit)[-1]
    assert e["action"] == "blocked" and e["spec"] == "SPEC-06" and e["draft_id"] == "D-0001"


def test_spec06_approved_draft_is_written_and_logged(ex, tracker, audit):
    ex.create(make_draft(), project="demo")
    assert len(tracker.issues) == 1
    assert read_audit(audit)[-1]["action"] == "created"


def test_spec06_only_executor_calls_create_issue():
    hits = sorted(p.name for p in (ROOT / "src" / "sentinel").rglob("*.py")
                  if ".create_issue(" in p.read_text(encoding="utf-8"))
    assert hits == ["executor.py"]
