import pytest

from conftest import ROOT, read_audit
from sentinel.agents.verifier import Verifier
from sentinel.context.baseline import Baseline


def finding(refs=("C-03",), conf=0.9, **extra):
    f = {"schema_version": "1.0", "finding_id": "F-0001", "project_id": "demo", "type": "scope_drift",
         "source_ref": "sim://demo/T-021/m1", "baseline_refs": list(refs), "classification": "new_scope",
         "confidence": conf, "evidence": ["request: SSO"], "created_at": "2026-11-30T10:00:00+00:00"}
    f.update(extra)
    return f


@pytest.fixture
def verifier(write_cfg, cfg_dir, audit):
    write_cfg()
    return Verifier(Baseline.load(ROOT / "data" / "synthetic" / "sow.json"),
                    project="demo", audit=audit, config_dir=cfg_dir)


def test_spec02_missing_clause_is_rejected(verifier):
    v = verifier.verify(finding(refs=("C-99",)))
    assert v["verifier"]["verdict"] == "reject" and "C-99" in v["verifier"]["reason"]


def test_spec02_rejection_is_logged_with_reason(verifier, audit):
    verifier.verify(finding(refs=("C-99",)))
    e = read_audit(audit)[-1]
    assert e["spec"] == "SPEC-02" and e["action"] == "rejected" and "C-99" in e["reason"]
    assert e["input"] == "sim://demo/T-021/m1" and e["verdict"] == "reject"


def test_spec02_rejected_finding_never_reaches_the_card_list(verifier):
    good, bad = finding(), finding(refs=("C-99",), finding_id="F-0002")
    shown = verifier.card_list([good, bad])
    assert [f["finding_id"] for f in shown] == ["F-0001"]


def test_spec02_confidence_below_threshold_is_rejected(verifier):
    assert verifier.verify(finding(conf=0.69))["verifier"]["verdict"] == "reject"
    assert verifier.verify(finding(conf=0.70))["verifier"]["verdict"] == "pass"


def test_spec02_valid_finding_passes_and_is_logged(verifier, audit):
    v = verifier.verify(finding())
    assert v["verifier"]["verdict"] == "pass"
    assert read_audit(audit)[-1]["action"] == "verified"


def test_spec02_no_refs_needs_open_question(verifier):
    assert verifier.verify(finding(refs=()))["verifier"]["verdict"] == "reject"
    ok = verifier.verify(finding(refs=(), open_question="Which clause covers a loyalty scheme?"))
    assert ok["verifier"]["verdict"] == "pass"


def test_spec02_verifier_does_not_use_a_model():
    import inspect
    import sentinel.agents.verifier as mod
    assert "llm" not in inspect.getsource(mod).lower().replace("# no llm", "")
