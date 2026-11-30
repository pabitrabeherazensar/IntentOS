"""The only module that writes to a tracker (AGT-6, ACT-1, ACT-6)."""
import copy
from dataclasses import dataclass
from datetime import datetime, timezone

from sentinel.guardrails.killswitch import check
from sentinel.guardrails.schema_check import SchemaError, validate
from sentinel.trackers.render import render_issue


class WriteBlocked(Exception):
    pass


@dataclass
class Result:
    status: str  # "created" or "duplicate"
    issue_id: str


class Executor:
    def __init__(self, tracker, audit, config_dir=None):
        self._tracker, self._audit, self._cfg = tracker, audit, config_dir

    def _block(self, project, draft_id, reason):
        self._audit.append(spec="SPEC-06", project=project, draft_id=draft_id,
                           action="blocked", reason=reason)
        raise WriteBlocked(reason)

    def approve(self, draft: dict, approver: str, project: str, edited: bool = False) -> Result:
        """Record the owner's approval, then create. The card calls this, never the tracker."""
        d = copy.deepcopy(draft)
        check(project, tier=2, audit=self._audit, config_dir=self._cfg, draft_id=d.get("draft_id"))
        d["approval"] = {"status": "edited" if edited else "approved", "approver": approver,
                         "at": datetime.now(timezone.utc).isoformat()}
        self._audit.append(spec="SPEC-05", project=project, draft_id=d["draft_id"], action="approved",
                           input=d["source_refs"], output=d["title"], decision={"by": approver, **d["approval"]})
        return self.create(d, project)

    def reject(self, draft: dict, approver: str, project: str) -> None:
        self._audit.append(spec="SPEC-05", project=project, draft_id=draft["draft_id"], action="rejected",
                           input=draft["source_refs"], decision={"by": approver, "status": "rejected"})

    def create(self, draft: dict, project: str) -> Result:
        draft_id = draft.get("draft_id")
        try:
            validate(draft, "draft.v1.json")
        except SchemaError as e:
            self._block(project, draft_id, f"schema: {e}")
        check(project, tier=2, audit=self._audit, config_dir=self._cfg, draft_id=draft_id)
        a = draft["approval"]
        if a["status"] not in ("approved", "edited") or not a.get("approver") or not a.get("at"):
            self._block(project, draft_id, "no recorded approval")
        existing = self._tracker.find_by_dedupe_key(draft["dedupe_key"])  # ACT-6
        if existing:
            self._audit.append(spec="SPEC-08", project=project, draft_id=draft_id, action="duplicate",
                               issue_id=existing, decision={"by": a["approver"]})
            return Result("duplicate", existing)
        issue_id = self._tracker.create_issue(render_issue(draft))
        self._audit.append(spec="SPEC-06", project=project, draft_id=draft_id, action="created",
                           decision={"by": a["approver"], "at": a["at"], "status": a["status"]},
                           issue_id=issue_id, output=draft["title"], input=draft["source_refs"])
        return Result("created", issue_id)

    def record_cost(self, project: str, draft_id: str, kind: str, calls: float) -> None:
        """CST-10: model calls spent per approved story or bug. Audit only, no tracker write."""
        self._audit.append(spec="SPEC-10", project=project, draft_id=draft_id, action="cost_recorded",
                           kind=kind, calls=calls)

    def comment(self, issue_id: str, body: str, project: str) -> None:
        check(project, tier=1, audit=self._audit, config_dir=self._cfg, issue_id=issue_id)
        self._tracker.add_comment(issue_id, body)
        self._audit.append(spec="SPEC-09", project=project, action="commented", issue_id=issue_id)
