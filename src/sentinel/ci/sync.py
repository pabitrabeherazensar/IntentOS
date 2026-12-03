"""Failed CI runs to bug drafts (SPEC-15). Drafting goes through Assistant.bug_from_run_file, so schema checks,
masking, the budget and the audit log are the ones already in place. Nothing is queued or created here.
State holds run ids only, never text (DAT-8).
"""
import json
from pathlib import Path

from sentinel.ci.junit import JUnitError, parse_failures, pick_screenshot

MAX_CASES = 20  # failed tests drafted per sync, so one bad nightly run cannot spend the whole budget


class CISync:
    def __init__(self, provider, assistant, audit, state_path, project, user, opts: dict):
        self.provider, self.assistant, self.audit = provider, assistant, audit
        self.state_path, self.project, self.user, self.opts = Path(state_path), project, user, opts

    def _load(self) -> dict:
        try:
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"seen": {}}

    def _save(self, state: dict) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    def run(self) -> dict:
        state = self._load()
        seen = state.setdefault("seen", {})
        res = {"status": "done", "processed": 0, "skipped_seen": 0, "capped": False, "paused": False,
               "message": "", "results": []}
        drafted = 0

        def add(b, test, status, message, drafts=()):
            res["results"].append({"run": b.run_id, "test": test, "link": b.link, "status": status,
                                   "message": message, "drafts": list(drafts)})
            self.audit.append(spec="SPEC-15", project=self.project, action="ci_case", run_id=b.run_id,
                              test_id=test, status=status, requested_by=self.user)

        for b in self.provider.failed_runs(self.opts["since"], self.opts["max_runs"]):
            if b.run_id in seen:
                res["skipped_seen"] += 1
                continue
            if b.error or not b.junit:
                add(b, "-", "no_results", b.error or "No JUnit XML was found for this run.")
                continue  # not marked seen, so it is tried again next time
            env = self.opts.get("environment") or b.environment or "CI"
            cases, bad = [], False
            for i, xml in enumerate(b.junit):
                try:
                    cases += parse_failures(xml, env, f"{b.run_id}-f{i}")
                except JUnitError as e:
                    add(b, "-", "invalid", str(e))
                    bad = True
            stop = False
            for case in cases:
                if drafted >= MAX_CASES:
                    res["capped"] = stop = True
                    break
                shot = pick_screenshot(case, b.files)
                log = case["log_text"] if case["log_text"].strip() else b.log_text
                if not shot:
                    add(b, case["test_id"], "needs_evidence",
                        f"No screenshot found for {case['test_id']}. Save one named after the test, or mark it "
                        "with [[ATTACHMENT|file.png]] in the test output.")
                    continue
                if not log.strip():
                    add(b, case["test_id"], "needs_evidence", f"No log found for {case['test_id']}.")
                    continue
                run = {**case["run"], "screenshot": None, "log": None}
                r = self.assistant.bug_from_run_file(self.user, json.dumps(run).encode(), shot, log)
                if r.status == "paused":
                    res.update(status="paused", paused=True, message=r.message)
                    stop = True
                    break
                drafted += 1
                add(b, case["test_id"], r.status, r.message, r.drafts)
            if stop:
                break
            if not bad:
                seen[b.run_id] = "done"
                self._save(state)
                res["processed"] += 1
        self.audit.append(spec="SPEC-15", project=self.project, action="ci_sync", processed=res["processed"],
                          skipped_seen=res["skipped_seen"], capped=res["capped"], paused=res["paused"])
        return res
