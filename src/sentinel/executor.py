"""The only module that writes to a tracker (AGT-6, ACT-1, ACT-6)."""
import copy
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from sentinel.config import load_project
from sentinel.guardrails.killswitch import check
from sentinel.guardrails.schema_check import SchemaError, validate
from sentinel.trackers.render import render_issue


class WriteBlocked(Exception):
    pass


@dataclass
class Result:
    status: str  # "created" or "duplicate"
    issue_id: str
    evidence: tuple = ()  # links to evidence stored with a created bug


TEXT_EXT, IMAGE_EXT, MAX_EVIDENCE = {".log", ".txt"}, {".png", ".jpg", ".jpeg"}, 5_000_000


class Executor:
    def __init__(self, tracker, audit, config_dir=None, evidence_dir=None):
        self._tracker, self._audit, self._cfg = tracker, audit, config_dir
        self._evidence_dir = evidence_dir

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
        return Result("created", issue_id, self._attach_evidence(draft, project, issue_id))

    def _attach_evidence(self, draft: dict, project: str, issue_id: str) -> tuple:
        """Store a bug's evidence files with the issue and link them in a comment (SPEC-15).

        Runs only after an approved create. Files must sit inside the evidence folder, be a log or image,
        and be small. Screenshots go only when `evidence.attach_screenshots` is on (they cannot be masked, DAT-9).
        A failed upload never loses the issue.
        """
        paths = draft.get("evidence") or []
        if draft["kind"] != "bug" or not paths or not hasattr(self._tracker, "store_evidence"):
            return ()
        did = draft["draft_id"]
        allow_images = bool((load_project(project, self._cfg).get("evidence") or {}).get("attach_screenshots"))
        root = Path(self._evidence_dir).resolve() if self._evidence_dir else None
        files = []
        for raw in paths:
            p, why = Path(raw), None
            try:
                rp = p.resolve()
            except OSError:
                rp = p
            if root is None or root not in rp.parents:
                why = "outside the evidence folder"
            elif not rp.is_file():
                why = "file not found"
            elif rp.suffix.lower() not in TEXT_EXT | IMAGE_EXT:
                why = "file type not allowed"
            elif rp.stat().st_size > MAX_EVIDENCE:
                why = "file too large"
            elif rp.suffix.lower() in IMAGE_EXT and not allow_images:
                self._audit.append(spec="SPEC-15", project=project, draft_id=did, action="evidence_skipped",
                                   file=rp.name, reason="screenshot not attached: evidence.attach_screenshots is off (DAT-9)")
                continue
            if why:
                self._audit.append(spec="SPEC-15", project=project, draft_id=did, action="evidence_refused",
                                   file=p.name, reason=why)
                continue
            files.append((rp.name, rp.read_bytes()))
        if not files:
            return ()
        folder = hashlib.sha1(draft["dedupe_key"].encode()).hexdigest()[:12]
        try:
            urls = list(self._tracker.store_evidence(folder, files))
            lines = ["AI-generated. Evidence for this bug, attached after owner approval:"]
            for (name, _), url in zip(files, urls):
                image = Path(name).suffix.lower() in IMAGE_EXT
                lines.append(f"- [{name}]({url})")
                if image:
                    lines.append(f"![{name}]({url}?raw=true)")
            self._tracker.add_comment(issue_id, "\n".join(lines))
        except Exception as e:  # the approved issue already exists; do not lose it over its attachments
            self._audit.append(spec="SPEC-15", project=project, draft_id=did, action="evidence_failed",
                               issue_id=issue_id, reason=type(e).__name__)
            return ()
        self._audit.append(spec="SPEC-15", project=project, draft_id=did, action="evidence_attached",
                           issue_id=issue_id, files=[n for n, _ in files], urls=urls,
                           screenshots_attested=any(Path(n).suffix.lower() in IMAGE_EXT for n, _ in files))
        return tuple(urls)

    def record_cost(self, project: str, draft_id: str, kind: str, calls: float) -> None:
        """CST-10: model calls spent per approved story or bug. Audit only, no tracker write."""
        self._audit.append(spec="SPEC-10", project=project, draft_id=draft_id, action="cost_recorded",
                           kind=kind, calls=calls)

    def comment(self, issue_id: str, body: str, project: str) -> None:
        check(project, tier=1, audit=self._audit, config_dir=self._cfg, issue_id=issue_id)
        self._tracker.add_comment(issue_id, body)
        self._audit.append(spec="SPEC-09", project=project, action="commented", issue_id=issue_id)
