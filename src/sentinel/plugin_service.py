"""What the Claude Code plugin can do (SPEC-13). Plain Python so it tests without the MCP SDK.

The MCP server (mcp_server.py) only forwards to this class. The approver is the operating-system user
known to the server, never a name the model supplies (ACT-1). Drafting masks files before any model (DAT-2).
Only the owner/executor path writes to a tracker (AGT-6); this class holds no tracker.
"""
import getpass
from pathlib import Path

from sentinel.ci.bundle import BundleError
from sentinel.ci.client import CIError
from sentinel.ci.config import CIConfigError
from sentinel.ci.sync import CISync
from sentinel.config import load_project
from sentinel.sources.config import SourceConfigError
from sentinel.sources.graph_auth import AuthRequired
from sentinel.sources.graph_client import GraphError
from sentinel.sources.sync import Sync

MAX_FILE = 1_000_000


def _reply(r) -> dict:
    f = r.finding or {}
    return {"status": r.status, "message": r.message, "drafts": r.drafts,
            "classification": f.get("classification")}


def _invalid(message: str) -> dict:
    return {"status": "invalid", "message": message, "drafts": [], "classification": None}


def _read(path: str, what: str) -> tuple[bytes | None, str | None]:
    p = Path(path)
    if not p.is_file():
        return None, f"I could not find the {what} file. Check the path and try again."
    if p.stat().st_size > MAX_FILE:
        return None, f"The {what} file is too large. The limit is 1 MB."
    return p.read_bytes(), None


class PluginService:
    def __init__(self, assistant, owner, queue, audit, project, config_dir=None, user=None,
                 sources=None, state_path=None, ci=None, ci_state_path=None):
        self.assistant, self.owner, self.queue, self.audit = assistant, owner, queue, audit
        self.project, self._cfg = project, config_dir
        self.sources = sources
        self.state_path = Path(state_path or ".sentinel/audit/sync_state.json")
        self.ci = ci
        self.ci_state_path = Path(ci_state_path or ".sentinel/audit/ci_state.json")
        self.user = user or getpass.getuser()
        self._drafts: dict[str, dict] = {}

    # ---- drafting: nothing here writes to a tracker ------------------------------------------
    def draft_story(self, path: str, source_label: str | None = None) -> dict:
        raw, err = _read(path, "discussion")
        if err:
            return _invalid(err)
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            return _invalid("The discussion file must be plain UTF-8 text.")
        label = source_label or f"file:{Path(path).name}"
        return self._keep(_reply(self.assistant.story_from_text(self.user, text, label)))

    def draft_bug(self, run_path: str, screenshot_path: str | None = None, log_path: str | None = None) -> dict:
        raw, err = _read(run_path, "run result")
        if err:
            return _invalid(err)
        shot = log = None
        if screenshot_path:
            shot, err = _read(screenshot_path, "screenshot")
            if err:
                return _invalid(err)
        if log_path:
            blob, err = _read(log_path, "log")
            if err:
                return _invalid(err)
            log = blob.decode("utf-8", errors="replace")
        return self._keep(_reply(self.assistant.bug_from_run_file(self.user, raw, shot, log)))

    # ---- Teams and Outlook (SPEC-14): read-only, drafts only -------------------------------------
    def sync_sources(self) -> dict:
        """Read opted-in channels and the shared mailbox, return masked story drafts. Creates nothing."""
        if self.sources is None:
            return {"status": "error", "message": "Teams and Outlook sources are not set up.", "results": []}
        try:
            sources, max_threads = self.sources.build()
            res = Sync(sources, self.assistant, self.audit, self.state_path, self.project, self.user,
                       max_threads).run()
        except (SourceConfigError, AuthRequired, GraphError) as e:
            return {"status": "error", "message": str(e), "results": []}
        for r in res["results"]:
            self._keep({"drafts": r["drafts"]})
        return res

    # ---- CI/CD failed runs (SPEC-15): read-only, drafts only ----------------------------------------
    def sync_ci(self) -> dict:
        """Read failed CI runs (JUnit XML, screenshots, logs) and return masked bug drafts. Creates nothing."""
        if self.ci is None:
            return {"status": "error", "message": "CI sync is not set up.", "results": []}
        try:
            provider, opts = self.ci.build()
            res = CISync(provider, self.assistant, self.audit, self.ci_state_path, self.project, self.user,
                         opts).run()
        except (CIConfigError, CIError, BundleError) as e:
            return {"status": "error", "message": str(e), "results": []}
        for r in res["results"]:
            self._keep({"drafts": r["drafts"]})
        return res

    def ci_status(self) -> dict:
        if self.ci is None:
            return {"enabled": False, "problems": ["CI sync is not set up."]}
        return self.ci.status()

    def source_status(self) -> dict:
        if self.sources is None:
            return {"enabled": False, "problems": ["Teams and Outlook sources are not set up."]}
        return self.sources.status()

    def _keep(self, reply: dict) -> dict:
        for d in reply["drafts"]:
            self._drafts[d["draft_id"]] = d
        return reply

    def edit_draft(self, draft_id: str, changes: dict) -> dict:
        d = self._drafts.get(draft_id)
        if d is None:
            raise ValueError(f"No draft {draft_id} in this session")
        new = self.assistant.edit(self.user, d, changes)
        self._drafts[draft_id] = new
        return new

    def submit_draft(self, draft_id: str) -> str:
        d = self._drafts.get(draft_id)
        if d is None:
            raise ValueError(f"No draft {draft_id} in this session. Draft it again first.")
        return self.assistant.submit(self.user, d)

    # ---- owner side ---------------------------------------------------------------------------
    def list_queue(self) -> list[dict]:
        return [{"item_id": it["item_id"], "kind": it["kind"], "title": it["draft"]["title"],
                 "requested_by": it.get("requested_by"), "source_refs": it["draft"]["source_refs"]}
                for it in self.queue.pending()]

    def approve(self, item_id: str) -> dict:
        """No approver argument: the approver is the OS user. Raises ActionBlocked if the kill switch is on."""
        res = self.owner.approve(item_id, self.user)
        return {"status": res.status, "issue_id": res.issue_id, "evidence": list(res.evidence)}

    def reject(self, item_id: str) -> dict:
        self.owner.reject(item_id, self.user)
        return {"status": "rejected"}

    def kill_switch_status(self) -> dict:
        return {"project": self.project, "kill_switch": bool(load_project(self.project, self._cfg).get("kill_switch"))}
