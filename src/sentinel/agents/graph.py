"""LangGraph wiring: classify -> estimate -> verify -> draft. A rejected finding ends the run."""
from typing import TypedDict

from langgraph.graph import END, StateGraph

from sentinel.agents.scope_drift import FindingRejected


class State(TypedDict, total=False):
    masked_text: str
    source_ref: str
    thread: list
    finding: dict
    verified: dict
    drafts: list
    draft_for: tuple


def build_graph(scope_agent, risk_agent, verifier, story_agent):
    def classify(s: State) -> State:
        try:
            return {"finding": scope_agent.run(s["masked_text"], s["source_ref"])}
        except FindingRejected:  # already logged by the agent; other errors must surface
            return {"finding": None}

    def estimate(s: State) -> State:
        return {"finding": risk_agent.estimate(s["finding"])}

    def verify(s: State) -> State:
        return {"verified": verifier.verify(s["finding"])}

    def draft(s: State) -> State:
        f = s["verified"]
        wanted = s.get("draft_for") or ("new_scope",)
        return {"drafts": story_agent.story_from_thread(s["thread"], f) if f["classification"] in wanted else []}

    g = StateGraph(State)
    g.add_node("classify", classify)
    g.add_node("estimate", estimate)
    g.add_node("verify", verify)
    g.add_node("draft", draft)
    g.set_entry_point("classify")
    g.add_conditional_edges("classify", lambda s: "estimate" if s.get("finding") else END)
    g.add_edge("estimate", "verify")
    g.add_conditional_edges("verify", lambda s: "draft" if s["verified"]["verifier"]["verdict"] == "pass" else END)
    g.add_edge("draft", END)
    return g.compile()
