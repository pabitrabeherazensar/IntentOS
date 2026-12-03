"""Read threads from the sources and turn each new one into a story draft (SPEC-14).

Drafting goes through Assistant.story_from_text, so masking, the verifier, the budget and the audit log
are the ones already in place. Nothing is queued or created here. State holds ids only, never text (DAT-8).
"""
import json
from pathlib import Path


class Sync:
    def __init__(self, sources, assistant, audit, state_path, project, user, max_threads=10):
        self.sources, self.assistant, self.audit = sources, assistant, audit
        self.state_path, self.project, self.user, self.max_threads = Path(state_path), project, user, max_threads

    def _load(self) -> dict:
        try:
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"seen": {}}

    def _save(self, state: dict) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    def _threads(self):
        for source in self.sources:
            yield from source.threads()

    def run(self) -> dict:
        state = self._load()
        seen = state.setdefault("seen", {})
        res = {"status": "done", "processed": 0, "skipped_seen": 0, "capped": False, "paused": False,
               "message": "", "results": []}
        for t in self._threads():
            if seen.get(t["thread_id"]) == t["last_id"]:
                res["skipped_seen"] += 1
                continue
            if res["processed"] >= self.max_threads:
                res["capped"] = True
                break
            r = self.assistant.story_from_text(self.user, t["text"], t["link"])
            if r.status == "paused":
                res.update(status="paused", paused=True, message=r.message)
                break
            seen[t["thread_id"]] = t["last_id"]
            self._save(state)
            res["processed"] += 1
            self.audit.append(spec="SPEC-14", project=self.project, action="source_thread", source=t["source"],
                              thread_id=t["thread_id"], status=r.status, requested_by=self.user)
            res["results"].append({"source": t["source"], "link": t["link"], "status": r.status,
                                   "message": r.message, "drafts": r.drafts,
                                   "classification": (r.finding or {}).get("classification")})
        self.audit.append(spec="SPEC-14", project=self.project, action="source_sync", processed=res["processed"],
                          skipped_seen=res["skipped_seen"], capped=res["capped"], paused=res["paused"])
        return res
