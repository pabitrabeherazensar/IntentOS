"""Budget wrapper around the one LLM client (CST-2, CST-7, CST-10)."""
from sentinel.config import load_project
from sentinel.llm.base import RateLimitError


class RunPaused(Exception):
    pass


class BudgetedLLM:
    def __init__(self, llm, project, run_id, audit, config_dir=None):
        self.llm, self.project, self.run_id = llm, project, run_id
        self.audit, self.config_dir = audit, config_dir
        self.calls = 0
        self.tokens = 0
        self.paused = False
        self._extra_calls = 0

    def _cfg(self):
        return load_project(self.project, self.config_dir)

    def _pause(self, reason):
        self.paused = True
        self.audit.append(spec="SPEC-10", project=self.project, run_id=self.run_id,
                          action="paused", reason=reason, calls=self.calls, tokens=self.tokens)
        raise RunPaused(f"run {self.run_id} paused: {reason}")

    def complete(self, prompt: str) -> str:
        if self.paused:
            raise RunPaused(f"run {self.run_id} is paused; a human must resume it")
        b = self._cfg()["budget"]
        if self.calls >= b["max_calls"] + self._extra_calls or self.tokens >= b["max_tokens"]:
            self._pause("cap_reached")
        try:
            res = self.llm.complete(prompt)
        except RateLimitError:
            self._pause("rate_limit")
        self.calls += 1
        self.tokens += res.tokens
        return res.text

    def resume(self, human_ok: bool, by: str, extra_calls: int = 0):
        if human_ok is not True or not by:
            raise ValueError("resume needs an explicit human OK and a name")
        self.paused = False
        self._extra_calls += extra_calls
        self.audit.append(spec="SPEC-10", project=self.project, run_id=self.run_id,
                          action="resumed", decision={"by": by, "ok": True})

    def revision_allowed(self, round_no: int) -> bool:
        if round_no > self._cfg().get("max_revision_rounds", 2):
            self.audit.append(spec="SPEC-10", project=self.project, run_id=self.run_id,
                              action="stopped", reason="revision_cap", round=round_no)
            return False
        return True

    def record_approved(self, kind: str) -> dict:
        rec = {"kind": kind, "calls": self.calls}
        self.audit.append(spec="SPEC-10", project=self.project, run_id=self.run_id,
                          action="cost_recorded", **rec)
        return rec
