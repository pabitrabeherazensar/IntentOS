import json
import statistics

import pytest

from conftest import ROOT
from sentinel.agents.schedule_risk import ScheduleRiskAgent, load_items
from sentinel.agents.verifier import Verifier
from sentinel.context.baseline import Baseline
from sentinel.llm.fake import FakeLLM

ITEMS = load_items(ROOT / "data" / "synthetic" / "sprints.json")


def finding(**kw):
    f = {"schema_version": "1.0", "finding_id": "F-0001", "project_id": "demo", "type": "scope_drift",
         "source_ref": "sim://demo/T-021/m1", "baseline_refs": ["C-03"], "classification": "new_scope",
         "confidence": 0.9, "evidence": ["request: SSO"], "created_at": "2026-11-30T10:00:00+00:00"}
    f.update(kw)
    return f


def agent(ids):
    return ScheduleRiskAgent(FakeLLM(replies=[json.dumps({"comparable_ids": ids})]), ITEMS)


@pytest.fixture
def verifier(write_cfg, cfg_dir, audit):
    write_cfg()
    return Verifier(Baseline.load(ROOT / "data" / "synthetic" / "sow.json"), "demo", audit,
                    config_dir=cfg_dir, sprints=ITEMS)


def test_spec04_impact_lists_its_inputs():
    f = agent(["SP1-03", "SP1-04", "SP2-01"]).estimate(finding())
    assert f["impact_days"]["inputs"] == ["SP1-03", "SP1-04", "SP2-01"]
    assert f["impact_days"]["value"] == statistics.median([3, 2, 4]) == 3
    assert f["impact_days"]["method"] == "median_cycle_days"


def test_spec04_verifier_recomputes_the_same_value(verifier):
    f = agent(["SP3-01", "SP3-02"]).estimate(finding())
    assert verifier.verify(f)["verifier"]["verdict"] == "pass"


def test_spec04_mismatched_calculation_is_rejected(verifier):
    f = agent(["SP3-01", "SP3-02"]).estimate(finding())
    f["impact_days"]["value"] = 1
    v = verifier.verify(f)
    assert v["verifier"]["verdict"] == "reject" and "impact" in v["verifier"]["reason"]


def test_spec04_unknown_comparable_ids_are_rejected_by_agent_and_verifier(verifier):
    assert "impact_days" not in agent(["SP9-99"]).estimate(finding())
    f = finding(impact_days={"value": 3, "method": "median_cycle_days", "inputs": ["SP9-99"]})
    assert verifier.verify(f)["verifier"]["verdict"] == "reject"


def test_spec04_only_new_scope_gets_an_estimate():
    f = agent(["SP1-03"]).estimate(finding(classification="in_scope"))
    assert "impact_days" not in f
