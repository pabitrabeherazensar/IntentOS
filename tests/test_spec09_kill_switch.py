import pytest

from conftest import make_draft, read_audit
from sentinel.executor import Executor
from sentinel.guardrails.killswitch import ActionBlocked, check


def test_spec09_kill_switch_blocks_tier2_write(write_cfg, cfg_dir, audit, tracker):
    write_cfg(kill_switch=True)
    ex = Executor(tracker=tracker, audit=audit, config_dir=cfg_dir)
    with pytest.raises(ActionBlocked):
        ex.create(make_draft(), project="demo")
    assert tracker.issues == []


def test_spec09_kill_switch_blocks_tier1_comment(write_cfg, cfg_dir, audit, tracker):
    write_cfg(kill_switch=True)
    ex = Executor(tracker=tracker, audit=audit, config_dir=cfg_dir)
    with pytest.raises(ActionBlocked):
        ex.comment("ISSUE-1", "AI-generated note", project="demo")
    assert tracker.comments == []
    with pytest.raises(ActionBlocked):
        check("demo", tier=1, audit=audit, config_dir=cfg_dir)


def test_spec09_block_is_logged(write_cfg, cfg_dir, audit):
    write_cfg(kill_switch=True)
    with pytest.raises(ActionBlocked):
        check("demo", tier=2, audit=audit, config_dir=cfg_dir)
    e = read_audit(audit)[-1]
    assert e["action"] == "blocked" and e["spec"] == "SPEC-09" and e["tier"] == 2


def test_spec09_switch_off_allows_actions_again(write_cfg, cfg_dir, audit, tracker):
    ex = Executor(tracker=tracker, audit=audit, config_dir=cfg_dir)
    write_cfg(kill_switch=True)
    with pytest.raises(ActionBlocked):
        ex.create(make_draft(), project="demo")
    write_cfg(kill_switch=False)  # read on every action, no caching
    ex.create(make_draft(), project="demo")
    assert len(tracker.issues) == 1
