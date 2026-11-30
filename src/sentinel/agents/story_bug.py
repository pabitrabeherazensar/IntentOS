"""Story and bug agent. SPEC-11: story from a masked team discussion."""
import itertools
import re

from sentinel.agents.common import ModelOutputInvalid, ask_json
from sentinel.guardrails.schema_check import validate

_ids = itertools.count(1)

STORY_PROMPT = """Turn the masked team discussion into user stories in Given / When / Then.
Reply with JSON only: {{"stories": [{{"title", "given": [line], "when": [line], "then": [line], "open_questions": [string]}}]}}
where each line is {{"text": ..., "quote": exact words copied from the discussion or clauses that support it}}.
One story per outcome, one When per story. If a detail is not in the discussion or clauses, leave quote empty
and add it to open_questions. Never invent a requirement.

Related SOW clauses:
{clauses}

Discussion (masked):
{thread}
"""


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower()).strip()


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


class StoryBugAgent:
    def __init__(self, llm, baseline, project_id, audit=None):
        self.llm, self.baseline, self.project_id, self.audit = llm, baseline, project_id, audit

    def _log(self, **f):
        if self.audit:
            self.audit.append(project=self.project_id, **f)

    def story_from_thread(self, thread: list[dict], finding: dict) -> list[dict]:
        """thread: [{masked_text, source_ref}]. Returns validated pending drafts."""
        thread_text = "\n".join(m["masked_text"] for m in thread)
        refs = [r for r in finding.get("baseline_refs", []) if r in self.baseline.ids]
        clause_text = "\n".join(f"{r}: {self.baseline.get(r)['text']}" for r in refs)
        source_refs = [m["source_ref"] for m in thread]
        try:
            out = ask_json(self.llm, STORY_PROMPT.format(clauses=clause_text or "(none)", thread=thread_text),
                           "model-story.v1.json")
        except ModelOutputInvalid as e:
            self._log(spec="SPEC-11", action="no_draft", input=source_refs, reason=str(e))
            return []
        ground = _norm(thread_text + " " + clause_text)
        drafts = []
        for s in out["stories"]:
            for d in self._to_drafts(s, ground, source_refs, finding):
                validate(d, "draft.v1.json")
                self._log(spec="SPEC-11", action="drafted", input=source_refs, output=d["title"],
                          draft_id=d["draft_id"], finding_id=finding.get("finding_id"))
                drafts.append(d)
        if not drafts:
            self._log(spec="SPEC-11", action="no_draft", input=source_refs, reason="nothing grounded")
        return drafts

    def _to_drafts(self, s, ground, source_refs, finding):
        questions = list(s["open_questions"])

        def grounded(lines):
            keep = []
            for ln in lines:
                if ln["quote"] and _norm(ln["quote"]) in ground:
                    keep.append(ln["text"])
                else:
                    questions.append(f"Unconfirmed: {ln['text']}")
            return keep

        whens, thens = grounded(s["when"]), grounded(s["then"])
        if not whens or not thens:
            return []
        if len(whens) > 1 and len(whens) != len(thens):
            self._log(spec="SPEC-11", action="no_draft", reason="several outcomes that cannot be split")
            return []
        pairs = list(zip(whens, thens)) if len(whens) > 1 else [(whens[0], None)]
        drafts = []
        for when, then in pairs:
            title = s["title"] if len(pairs) == 1 else f"{s['title']} ({when})"
            labels = ["AI-generated"] + (["new-scope"] if finding.get("classification") == "new_scope" else [])
            drafts.append({
                "schema_version": "1.0", "draft_id": f"D-{next(_ids):04d}", "kind": "story",
                "title": title, "given": [g["text"] for g in s["given"]], "when": [when],
                "then": [then] if then else thens, "source_refs": source_refs, "spec_ref": None,
                "open_questions": questions, "labels": labels,
                "dedupe_key": f"story|{source_refs[0]}|{_slug(title)}",
                "approval": {"status": "pending", "approver": None, "at": None},
            })
        return drafts
