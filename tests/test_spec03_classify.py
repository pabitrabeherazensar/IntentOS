import json
import re

import pytest

from conftest import ROOT, read_audit
from sentinel.agents.scope_drift import FindingRejected, ScopeDriftAgent
from sentinel.context.baseline import Baseline
from sentinel.guardrails.schema_check import validate
from sentinel.llm.fake import FakeLLM
from sentinel.guardrails.budget import BudgetedLLM

SOW = ROOT / "data" / "synthetic" / "sow.json"
SSO = "The client asked for single sign-on with their company Microsoft accounts."


def rule_based(prompt: str) -> str:
    """A fake model that reads only the clauses it was given."""
    if "single sign-on" in prompt.lower() and "C-03" in prompt:
        return json.dumps({"classification": "new_scope", "baseline_refs": ["C-03"], "confidence": 0.91})
    return json.dumps({"classification": "clarification", "baseline_refs": [], "confidence": 0.5,
                       "open_question": "Which clause covers this?"})


@pytest.fixture
def baseline():
    return Baseline.load(SOW)


def agent(baseline, llm, audit=None, k=3):
    return ScopeDriftAgent(llm, baseline, project_id="demo", audit=audit, top_k=k)


def test_spec03_sso_request_is_new_scope(baseline):
    f = agent(baseline, FakeLLM(reply_fn=rule_based)).run(SSO, "sim://demo/T-021/m1")
    assert f["classification"] == "new_scope" and f["type"] == "scope_drift"
    assert 0 <= f["confidence"] <= 1


def test_spec03_finding_cites_a_real_clause(baseline):
    f = agent(baseline, FakeLLM(reply_fn=rule_based)).run(SSO, "sim://demo/T-021/m1")
    assert f["baseline_refs"] == ["C-03"]
    assert all(r in baseline.ids for r in f["baseline_refs"])


def test_spec03_output_validates_against_schema(baseline):
    f = agent(baseline, FakeLLM(reply_fn=rule_based)).run(SSO, "sim://demo/T-021/m1")
    validate(f, "finding.v1.json")


def test_spec03_prompt_contains_only_retrieved_clauses(baseline):
    fake = FakeLLM(reply_fn=rule_based)
    agent(baseline, fake, k=3).run(SSO, "sim://demo/T-021/m1")
    in_prompt = set(re.findall(r"C-\d\d", fake.prompts[0]))
    assert "C-03" in in_prompt and len(in_prompt) <= 3 < len(baseline.ids)


def test_spec03_invalid_output_retried_once_then_rejected(baseline, audit):
    fake = FakeLLM(replies=["not json", "{\"classification\": \"new_scope\"}"])
    with pytest.raises(FindingRejected):
        agent(baseline, fake, audit=audit).run(SSO, "sim://demo/T-021/m1")
    assert fake.n == 2
    assert read_audit(audit)[-1]["action"] == "rejected"


def test_spec03_unknown_fields_in_model_output_are_rejected(baseline):
    bad = json.dumps({"classification": "new_scope", "baseline_refs": ["C-03"], "confidence": 0.9, "extra": 1})
    fake = FakeLLM(replies=[bad, bad])
    with pytest.raises(FindingRejected):
        agent(baseline, fake).run(SSO, "sim://demo/T-021/m1")


def test_spec03_retry_succeeds_when_second_reply_is_valid(baseline):
    good = json.dumps({"classification": "new_scope", "baseline_refs": ["C-03"], "confidence": 0.9})
    f = agent(baseline, FakeLLM(replies=["oops", good])).run(SSO, "sim://demo/T-021/m1")
    assert f["classification"] == "new_scope"


def test_spec03_works_through_budget_wrapper_and_logs(baseline, audit, write_cfg, cfg_dir):
    write_cfg()
    llm = BudgetedLLM(FakeLLM(reply_fn=rule_based), project="demo", run_id="r1", audit=audit, config_dir=cfg_dir)
    f = ScopeDriftAgent(llm, baseline, project_id="demo", audit=audit).run(SSO, "sim://demo/T-021/m1")
    assert f["baseline_refs"] == ["C-03"]
    assert any(e.get("spec") == "SPEC-03" and e["action"] == "classified" for e in read_audit(audit))
