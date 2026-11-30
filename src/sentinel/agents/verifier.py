"""Verifier (SPEC-02): plain code checks only, no model judges a finding (EVD-4)."""
import copy

from sentinel.config import load_project
from sentinel.guardrails.schema_check import SchemaError, validate


class Verifier:
    def __init__(self, baseline, project, audit, config_dir=None, sprints=None):
        self.baseline, self.project, self.audit, self.config_dir = baseline, project, audit, config_dir
        self.sprints = sprints or {}

    def _check(self, f: dict) -> str | None:
        """Return a rejection reason, or None when the finding passes."""
        try:
            validate({k: v for k, v in f.items() if k != "verifier"}, "finding.v1.json")
        except SchemaError as e:
            return f"schema: {e}"
        missing = [r for r in f["baseline_refs"] if r not in self.baseline.ids]
        if missing:
            return f"cited clause not in baseline: {', '.join(missing)}"
        if not f["baseline_refs"] and not f.get("open_question"):
            return "no citation and no open question"
        threshold = load_project(self.project, self.config_dir)["thresholds"]["confidence"]
        if f["confidence"] < threshold:
            return f"confidence {f['confidence']} below threshold {threshold}"
        if "impact_days" in f:
            from sentinel.agents.schedule_risk import recompute_matches  # SPEC-04
            if not recompute_matches(f["impact_days"], self.sprints):
                return "impact calculation does not match its inputs"
        return None

    def verify(self, finding: dict) -> dict:
        out = copy.deepcopy(finding)
        reason = self._check(finding)
        verdict = "reject" if reason else "pass"
        out["verifier"] = {"verdict": verdict, "reason": reason or "citations, confidence and inputs check out"}
        self.audit.append(spec="SPEC-02", project=self.project, finding_id=finding.get("finding_id"),
                          input=finding.get("source_ref"), output=finding.get("classification"),
                          verdict=verdict, reason=out["verifier"]["reason"],
                          action="rejected" if reason else "verified")
        return out

    def card_list(self, findings: list[dict]) -> list[dict]:
        """Only passed findings are ever shown to the owner."""
        return [v for v in (self.verify(f) for f in findings) if v["verifier"]["verdict"] == "pass"]
