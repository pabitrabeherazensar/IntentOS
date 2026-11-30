"""Wires the pieces together: masked + budgeted LLM, agents, graph, owner queue."""
from pathlib import Path

from sentinel.agents.graph import build_graph
from sentinel.agents.schedule_risk import ScheduleRiskAgent, load_items
from sentinel.agents.scope_drift import ScopeDriftAgent
from sentinel.agents.story_bug import StoryBugAgent
from sentinel.agents.verifier import Verifier
from sentinel.context.baseline import Baseline
from sentinel.guardrails.budget import BudgetedLLM
from sentinel.guardrails.masking import mask
from sentinel.llm.masked import MaskedLLM


def build_llm(real, project, run_id, audit, config_dir=None) -> BudgetedLLM:
    """Every call is masked first, then counted against the run budget."""
    return BudgetedLLM(MaskedLLM(real), project=project, run_id=run_id, audit=audit, config_dir=config_dir)


class Pipeline:
    def __init__(self, llm, project, audit, queue, data_dir, config_dir=None, evidence_dir=None):
        self.llm, self.project, self.audit, self.queue = llm, project, audit, queue
        data_dir = Path(data_dir)
        baseline = Baseline.load(data_dir / "sow.json")
        items = load_items(data_dir / "sprints.json")
        self.story_agent = StoryBugAgent(llm, baseline, project, audit, evidence_dir=evidence_dir)
        self.verifier = Verifier(baseline, project, audit, config_dir=config_dir, sprints=items)
        self.graph = build_graph(ScopeDriftAgent(llm, baseline, project, audit), ScheduleRiskAgent(llm, items, audit),
                                 self.verifier, self.story_agent)
        self._n = 0

    def _item_id(self) -> str:
        self._n += 1
        return f"I-{len(self.queue.all()) + 1:04d}"

    def analyse_thread(self, messages: list[dict], draft_for=("new_scope",)) -> tuple[dict, float]:
        """Mask, classify, verify and draft. Does not queue. Returns (graph output, model calls used)."""
        before = self.llm.calls
        thread = [{"masked_text": mask(m["text"]), "source_ref": m["link"]} for m in messages]
        text = "\n".join(t["masked_text"] for t in thread)
        out = self.graph.invoke({"masked_text": text,
                                 "source_ref": thread[0]["source_ref"], "thread": thread,
                                 "draft_for": tuple(draft_for)})
        out.setdefault("drafts", [])
        return out, self.llm.calls - before

    def analyse_run(self, run: dict) -> tuple[dict | None, int]:
        before = self.llm.calls
        d = self.story_agent.bug_from_run(run)
        return d, self.llm.calls - before

    def process_thread(self, messages: list[dict]) -> dict:
        """messages: raw feed messages. Masked here, before anything else sees them."""
        out, used = self.analyse_thread(messages)  # CST-10: calls shared by the thread's drafts
        for d in out["drafts"]:
            self.queue.add({"item_id": self._item_id(), "kind": "story", "finding": out["verified"], "draft": d,
                            "calls": used / len(out["drafts"])})
        return out

    def process_run(self, run: dict) -> dict | None:
        d, used = self.analyse_run(run)
        if d:
            self.queue.add({"item_id": self._item_id(), "kind": "bug", "finding": None, "draft": d, "calls": used})
        return d
