"""Chat assistant logic for PM, PO and BA (SPEC-12). Drafts only: it holds no tracker (AGT-6).

Everything typed or uploaded is masked before any model, storage or audit entry (DAT-2, DAT-8).
"""
import copy
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from sentinel.guardrails.budget import RunPaused
from sentinel.guardrails.masking import mask
from sentinel.guardrails.schema_check import SchemaError, validate

ROOT = Path(__file__).resolve().parents[2]
SAFE_RUN_DIR = (ROOT / "data" / "synthetic" / "runs").resolve()
MAX_FILE = 1_000_000
EDITABLE = {"title", "given", "when", "then", "severity", "open_questions"}
PAUSED = ("This run has used its model budget and is paused. A person needs to confirm before I continue.")


@dataclass
class Reply:
    status: str  # draft | needs_info | covered | no_bug | invalid | paused
    message: str
    drafts: list = field(default_factory=list)
    finding: dict | None = None


def _mask_value(v):
    if isinstance(v, str):
        return mask(v)
    if isinstance(v, list):
        return [_mask_value(x) for x in v]
    return v


class Assistant:
    def __init__(self, pipeline, queue, audit, project, evidence_dir=None, session="local"):
        self.pipeline, self.queue, self.audit, self.project = pipeline, queue, audit, project
        self.evidence_dir = Path(evidence_dir or ROOT / "audit" / "evidence")
        self.session, self._n = session, 0
        self._meta: dict[str, tuple[dict | None, float]] = {}

    def _log(self, action, **f):
        self.audit.append(spec="SPEC-12", project=self.project, action=action, **f)

    # ---- story from pasted text ------------------------------------------------------------
    def story_from_text(self, user: str, text: str, source_label: str | None = None) -> Reply:
        if len(text.split()) < 4:
            return Reply("needs_info", "Tell me a little more. Who wants what, and why? "
                                       "Paste the discussion or write a few sentences.")
        self._n += 1
        link = mask(source_label.strip()) if source_label and source_label.strip() else f"assistant://{self.session}/{self._n}"
        try:
            out, used = self.pipeline.analyse_thread([{"text": text, "link": link}], draft_for=("new_scope", "in_scope"))
        except RunPaused:
            return Reply("paused", PAUSED)
        verified = out.get("verified")
        self._log("assistant_draft", requested_by=user, input=mask(text), source=link,
                  verdict=(verified or {}).get("verifier", {}).get("verdict"))
        if not verified or verified["verifier"]["verdict"] != "pass":
            why = "" if not verified else f" ({verified['verifier']['reason']})"
            return Reply("needs_info", "I could not tie this to the contract clearly enough to draft a story" + why +
                                       ". Which part of the SOW does it relate to, and what should the user be able to do?",
                         finding=verified)
        if verified["classification"] == "clarification":
            q = verified.get("open_question") or "The SOW does not say this clearly."
            return Reply("needs_info", f"The contract is unclear here, so I will not draft a story yet. {q} "
                                       "Please clarify with the client, or tell me what was decided.", finding=verified)
        if not out["drafts"]:
            return Reply("needs_info", "I could not quote enough from your text to ground a story. "
                                       "Add the key sentence: what should happen, and for whom?", finding=verified)
        for d in out["drafts"]:
            self._meta[d["draft_id"]] = (verified, used / len(out["drafts"]))
        scope = "new scope (not in the SOW, so it needs a change request)" if verified["classification"] == "new_scope" \
            else "already in scope"
        return Reply("draft", f"Here is a draft. This looks like {scope}. Check it, edit what you like, "
                              "then send it for approval.", out["drafts"], verified)

    # ---- bug from a run file ---------------------------------------------------------------
    def bug_from_run_file(self, user: str, raw: bytes, screenshot: bytes | None = None,
                          log_text: str | None = None) -> Reply:
        if len(raw) > MAX_FILE:
            return Reply("invalid", "That file is too large. The limit is 1 MB.")
        try:
            run = json.loads(raw)
            validate(run, "run-result.v1.json")
        except (json.JSONDecodeError, UnicodeDecodeError):
            return Reply("invalid", "That file is not valid JSON. Please upload the run result file from your test tool.")
        except SchemaError as e:
            return Reply("invalid", f"That does not look like a run result file ({e}).")
        if run["status"] == "passed":
            self._log("assistant_draft", requested_by=user, input=run["run_id"], verdict="no_bug")
            return Reply("no_bug", "This run passed, so there is no bug to report.")
        run = {**run, "steps": [mask(x) for x in run["steps"]],  # DAT-2: no raw names or emails in drafts
               "expected": mask(run.get("expected") or ""), "actual": mask(run.get("actual") or "")}
        shot, log = self._evidence(run, screenshot, log_text)
        if not shot or not log:
            return Reply("invalid", "A bug needs both a screenshot and a log. Please upload the missing one.")
        run = {**run, "screenshot": shot, "log": log}
        try:
            d, used = self.pipeline.analyse_run(run)
        except RunPaused:
            return Reply("paused", PAUSED)
        self._log("assistant_draft", requested_by=user, input=run["run_id"], verdict="draft" if d else "no_draft")
        if not d:
            return Reply("needs_info", "I could not turn this run into a bug draft. Please check the run file.")
        self._meta[d["draft_id"]] = (None, used)
        return Reply("draft", "Here is a bug draft built from the run. Check the severity and wording, "
                              "then send it for approval.", [d])

    def _evidence(self, run, screenshot, log_text):
        rid = re.sub(r"[^A-Za-z0-9_-]", "_", run["run_id"])
        up = self.evidence_dir / "uploads"
        up.mkdir(parents=True, exist_ok=True)
        shot = log = None
        if screenshot:
            ext = ".png" if screenshot[:4] == b"\x89PNG" else ".jpg" if screenshot[:2] == b"\xff\xd8" else None
            if ext:
                shot = up / f"{rid}{ext}"
                shot.write_bytes(screenshot)
        elif run.get("screenshot"):
            shot = self._repo_file(run["screenshot"])
        if log_text:
            log = up / f"{rid}.masked.log"
            log.write_text(mask(log_text), encoding="utf-8")  # only the masked log is stored
        elif run.get("log"):
            log = self._repo_file(run["log"])
        return (str(shot) if shot else None), (str(log) if log else None)

    @staticmethod
    def _repo_file(rel: str):
        """Uploaded JSON may only point at the bundled synthetic runs, never at other files."""
        p = (ROOT / rel).resolve()
        return p if p.is_file() and SAFE_RUN_DIR in p.parents else None

    # ---- edit, send, resume -----------------------------------------------------------------
    def edit(self, user: str, draft: dict, changes: dict) -> dict:
        bad = set(changes) - EDITABLE
        if bad:
            raise ValueError(f"These fields cannot be changed here: {', '.join(sorted(bad))}")
        d = copy.deepcopy(draft)
        d.update({k: _mask_value(v) for k, v in changes.items()})
        try:
            validate(d, "draft.v1.json")
        except SchemaError as e:
            raise ValueError(f"That change is not valid: {e}") from e
        self._log("assistant_edit", by=user, draft_id=d["draft_id"], fields=sorted(changes))
        self._meta[d["draft_id"]] = self._meta.get(draft["draft_id"], (None, 0))
        return d

    def submit(self, user: str, draft: dict) -> str:
        """Queue the draft for the owner. Never writes to a tracker."""
        for it in self.queue.all():
            if it["draft"]["draft_id"] == draft["draft_id"] and it["status"] == "pending":
                return it["item_id"]
        validate(draft, "draft.v1.json")
        if draft["approval"]["status"] != "pending":
            raise ValueError("Only a pending draft can be sent for approval")
        finding, calls = self._meta.get(draft["draft_id"], (None, 0))
        item_id = self.pipeline._item_id()
        self.queue.add({"item_id": item_id, "kind": draft["kind"], "finding": finding, "draft": draft,
                        "calls": calls, "source": "assistant", "requested_by": user})
        self._log("assistant_submit", requested_by=user, draft_id=draft["draft_id"], item_id=item_id)
        return item_id

    def resume(self, user: str, human_ok: bool, extra_calls: int = 20) -> None:
        self.pipeline.llm.resume(human_ok=human_ok, by=user, extra_calls=extra_calls)
