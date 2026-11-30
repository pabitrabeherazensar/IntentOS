import pytest

from conftest import make_draft, read_audit
from sentinel.executor import Executor


@pytest.fixture
def ex(write_cfg, cfg_dir, audit, tracker):
    write_cfg()
    return Executor(tracker=tracker, audit=audit, config_dir=cfg_dir)


def pending():
    return make_draft(status="pending", approver=None, at=None)


def test_spec05_approve_creates_one_issue(ex, tracker):
    r = ex.approve(pending(), approver="owner", project="demo")
    assert len(tracker.issues) == 1 and r.status == "created" and r.issue_id == "ISSUE-1"


def test_spec05_issue_has_ai_generated_label_and_source_link(ex, tracker):
    ex.approve(pending(), approver="owner", project="demo")
    issue = tracker.issues[0]
    assert "AI-generated" in issue["labels"]
    assert "thread-1" in issue["body"] and "Given a user" in issue["body"]
    assert "<!-- dedupe:k-1 -->" in issue["body"]
    assert "Then they are signed in" in issue["body"] and "Source:" in issue["body"]


def test_spec05_approving_twice_creates_one_issue(ex, tracker):
    ex.approve(pending(), approver="owner", project="demo")
    ex.approve(pending(), approver="owner", project="demo")
    assert len(tracker.issues) == 1


def test_spec05_approval_is_recorded_in_the_audit_log(ex, audit):
    ex.approve(pending(), approver="owner", project="demo")
    actions = [e["action"] for e in read_audit(audit)]
    assert actions[-2:] == ["approved", "created"]
    e = read_audit(audit)[-2]
    assert e["decision"]["by"] == "owner" and e["decision"]["status"] == "approved" and e["spec"] == "SPEC-05"


def test_spec05_bug_body_has_environment_severity_evidence(ex, tracker):
    d = make_draft(kind="bug", status="pending", approver=None, at=None)
    d.update(actual="Blank page", severity="major", environment="chrome", evidence=["shot.png", "run.log"])
    ex.approve(d, approver="owner", project="demo")
    body = tracker.issues[0]["body"]
    assert "Actual: Blank page" in body and "Severity: major" in body and "shot.png" in body
    assert "Environment: chrome" in body


def test_spec05_rejected_draft_creates_nothing(ex, tracker, audit):
    ex.reject(pending(), approver="owner", project="demo")
    assert tracker.issues == []
    assert read_audit(audit)[-1]["action"] == "rejected"
