import pytest

from conftest import make_draft, read_audit
from sentinel.executor import Executor


@pytest.fixture
def ex(write_cfg, cfg_dir, audit, tracker):
    write_cfg()
    return Executor(tracker=tracker, audit=audit, config_dir=cfg_dir)


def pending(draft_id="D-0001", key="bug|TC-1|step2|blank-page"):
    d = make_draft(kind="bug", status="pending", approver=None, at=None)
    d.update(draft_id=draft_id, dedupe_key=key, actual="Blank page", severity="major",
             environment="chrome", evidence=["a.png", "b.log"])
    return d


def test_spec08_existing_dedupe_key_blocks_creation(ex, tracker):
    ex.approve(pending("D-0001"), approver="owner", project="demo")
    r = ex.approve(pending("D-0002"), approver="owner", project="demo")  # same key, new draft
    assert len(tracker.issues) == 1 and r.status == "duplicate"


def test_spec08_owner_sees_link_to_existing_item(ex):
    first = ex.approve(pending("D-0001"), approver="owner", project="demo")
    r = ex.approve(pending("D-0002"), approver="owner", project="demo")
    assert r.issue_id == first.issue_id


def test_spec08_different_key_still_creates(ex, tracker):
    ex.approve(pending("D-0001"), approver="owner", project="demo")
    r = ex.approve(pending("D-0002", key="bug|TC-2|step1|other"), approver="owner", project="demo")
    assert r.status == "created" and len(tracker.issues) == 2


def test_spec08_duplicate_decision_is_logged(ex, audit):
    ex.approve(pending("D-0001"), approver="owner", project="demo")
    ex.approve(pending("D-0002"), approver="owner", project="demo")
    e = read_audit(audit)[-1]
    assert e["spec"] == "SPEC-08" and e["action"] == "duplicate" and e["issue_id"] == "ISSUE-1"
    assert e["decision"]["by"] == "owner"
