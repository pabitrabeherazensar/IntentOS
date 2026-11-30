"""The only module that writes to a tracker (AGT-6, ACT-1)."""
import json
from pathlib import Path

import jsonschema

from sentinel.guardrails.killswitch import check

_SCHEMA = json.loads((Path(__file__).resolve().parents[2] / "schemas" / "draft.v1.json")
                     .read_text(encoding="utf-8"))


class WriteBlocked(Exception):
    pass


class Executor:
    def __init__(self, tracker, audit, config_dir=None):
        self._tracker, self._audit, self._cfg = tracker, audit, config_dir

    def _block(self, project, draft_id, reason):
        self._audit.append(spec="SPEC-06", project=project, draft_id=draft_id,
                           action="blocked", reason=reason)
        raise WriteBlocked(reason)

    def create(self, draft: dict, project: str) -> str:
        draft_id = draft.get("draft_id")
        try:
            jsonschema.validate(draft, _SCHEMA)
        except jsonschema.ValidationError as e:
            self._block(project, draft_id, f"schema: {e.message}")
        check(project, tier=2, audit=self._audit, config_dir=self._cfg, draft_id=draft_id)
        a = draft["approval"]
        if a["status"] not in ("approved", "edited") or not a.get("approver") or not a.get("at"):
            self._block(project, draft_id, "no recorded approval")
        issue_id = self._tracker.create_issue(draft)
        self._audit.append(spec="SPEC-06", project=project, draft_id=draft_id, action="created",
                           decision={"by": a["approver"], "at": a["at"], "status": a["status"]},
                           issue_id=issue_id, output=draft["title"], input=draft["source_refs"])
        return issue_id

    def comment(self, issue_id: str, body: str, project: str) -> None:
        check(project, tier=1, audit=self._audit, config_dir=self._cfg, issue_id=issue_id)
        self._tracker.add_comment(issue_id, body)
        self._audit.append(spec="SPEC-09", project=project, action="commented", issue_id=issue_id)
