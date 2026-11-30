import pytest

from conftest import read_audit
from sentinel.guardrails.budget import BudgetedLLM, RunPaused
from sentinel.llm.fake import FakeLLM


def make(write_cfg, cfg_dir, audit, llm=None, **kw):
    write_cfg(**kw)
    return BudgetedLLM(llm or FakeLLM(replies=["ok"] * 20, tokens_per_call=10),
                       project="demo", run_id="r1", audit=audit, config_dir=cfg_dir)


def test_spec10_run_pauses_at_cap(write_cfg, cfg_dir, audit):
    b = make(write_cfg, cfg_dir, audit, max_calls=2)
    b.complete("a")
    b.complete("b")
    with pytest.raises(RunPaused):
        b.complete("c")
    assert b.paused
    e = read_audit(audit)[-1]
    assert e["action"] == "paused" and e["spec"] == "SPEC-10"


def test_spec10_continue_requires_explicit_human_ok(write_cfg, cfg_dir, audit):
    b = make(write_cfg, cfg_dir, audit, max_calls=1)
    b.complete("a")
    with pytest.raises(RunPaused):
        b.complete("b")
    with pytest.raises(RunPaused):
        b.complete("b")  # still paused, no implicit continue
    with pytest.raises(ValueError):
        b.resume(human_ok=False, by="owner")
    b.resume(human_ok=True, by="owner", extra_calls=1)
    assert b.complete("b") == "ok"
    assert any(e["action"] == "resumed" and e["decision"]["by"] == "owner" for e in read_audit(audit))


def test_spec10_calls_and_tokens_are_counted_per_run(write_cfg, cfg_dir, audit):
    b = make(write_cfg, cfg_dir, audit)
    for p in "abc":
        b.complete(p)
    assert (b.calls, b.tokens) == (3, 30)
    b2 = BudgetedLLM(FakeLLM(replies=["x"], tokens_per_call=5), project="demo",
                     run_id="r2", audit=audit, config_dir=cfg_dir)
    b2.complete("a")
    assert (b2.calls, b2.tokens) == (1, 5)


def test_spec10_token_cap_pauses(write_cfg, cfg_dir, audit):
    b = make(write_cfg, cfg_dir, audit, max_tokens=15)
    b.complete("a")
    b.complete("b")  # 20 tokens used, over cap
    with pytest.raises(RunPaused):
        b.complete("c")


def test_spec10_rate_limit_pauses_not_crashes(write_cfg, cfg_dir, audit):
    llm = FakeLLM(replies=["ok"], tokens_per_call=1, raise_rate_limit_on={1})
    b = make(write_cfg, cfg_dir, audit, llm=llm)
    with pytest.raises(RunPaused):
        b.complete("a")
    assert read_audit(audit)[-1]["reason"] == "rate_limit"


def test_spec10_revision_loop_stops_after_two_rounds(write_cfg, cfg_dir, audit):
    b = make(write_cfg, cfg_dir, audit)
    assert b.revision_allowed(1) and b.revision_allowed(2)
    assert not b.revision_allowed(3)
    assert read_audit(audit)[-1]["reason"] == "revision_cap"


def test_spec10_calls_per_approved_item_metric(write_cfg, cfg_dir, audit):
    b = make(write_cfg, cfg_dir, audit)
    b.complete("a")
    b.complete("b")
    assert b.record_approved("story") == {"kind": "story", "calls": 2}
    assert read_audit(audit)[-1]["action"] == "cost_recorded"
