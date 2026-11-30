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

    def process_thread(self, messages: list[dict]) -> dict:
        """messages: raw feed messages. Masked here, before anything else sees them."""
        before = self.llm.calls
        thread = [{"masked_text": mask(m["text"]), "source_ref": m["link"]} for m in messages]
        out = self.graph.invoke({"masked_text": "\n".join(t["masked_text"] for t in thread),
                                 "source_ref": thread[0]["source_ref"], "thread": thread})
        out.setdefault("drafts", [])
        used = self.llm.calls - before  # CST-10: model calls spent on this thread, shared by its drafts
        for d in out["drafts"]:
            self.queue.add({"item_id": self._item_id(), "kind": "story", "finding": out["verified"], "draft": d,
                            "calls": used / len(out["drafts"])})
        return out

    def process_run(self, run: dict) -> dict | None:
        before = self.llm.calls
        d = self.story_agent.bug_from_run(run)
        if d:
            self.queue.add({"item_id": self._item_id(), "kind": "bug", "finding": None, "draft": d,
                            "calls": self.llm.calls - before})
        return d
