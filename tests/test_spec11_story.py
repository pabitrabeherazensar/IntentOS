import json

import pytest

from conftest import ROOT, read_audit
from sentinel.agents.story_bug import StoryBugAgent
from sentinel.context.baseline import Baseline
from sentinel.guardrails.masking import mask
from sentinel.guardrails.schema_check import validate
from sentinel.llm.fake import FakeLLM
from sentinel.sources.simulated import SimulatedFeed

THREADS = ROOT / "data" / "synthetic" / "threads.json"


@pytest.fixture(scope="module")
def thread():
    msgs = [m for m in SimulatedFeed(THREADS).messages() if m["thread_id"] == "T-022"]
    return [{"masked_text": mask(m["text"]), "source_ref": m["link"]} for m in msgs]


FINDING = {"classification": "new_scope", "baseline_refs": ["C-06"], "finding_id": "F-0001"}


def line(text, quote=""):
    return {"text": text, "quote": quote}


def story(**kw):
    s = {"title": "Customer pays with a saved card at checkout",
         "given": [line("a logged-in customer has a saved card")],
         "when": [line("they choose the saved card at checkout", "saved cards at checkout")],
         "then": [line("payment is taken with the saved card", "saved cards at checkout")],
         "open_questions": []}
    s.update(kw)
    return s


def agent(replies, audit=None):
    base = Baseline.load(ROOT / "data" / "synthetic" / "sow.json")
    return StoryBugAgent(FakeLLM(replies=[json.dumps({"stories": replies})]), base,
                         project_id="demo", audit=audit)


def test_spec11_thread_becomes_story_draft(thread):
    drafts = agent([story()]).story_from_thread(thread, FINDING)
    assert len(drafts) == 1
    d = drafts[0]
    validate(d, "draft.v1.json")
    assert d["kind"] == "story" and d["approval"]["status"] == "pending"
    assert d["given"] and d["when"] and d["then"]


def test_spec11_story_has_source_link_and_label(thread):
    d = agent([story()]).story_from_thread(thread, FINDING)[0]
    assert "AI-generated" in d["labels"]
    assert thread[0]["source_ref"] in d["source_refs"]
    assert d["dedupe_key"]


def test_spec11_ungrounded_detail_goes_to_open_questions(thread):
    s = story(then=[line("payment is taken with the saved card", "saved cards at checkout"),
                    line("the card is stored for 12 months", "stored for 12 months")])
    d = agent([s]).story_from_thread(thread, FINDING)[0]
    assert d["then"] == ["payment is taken with the saved card"]
    assert any("stored for 12 months" in q for q in d["open_questions"])


def test_spec11_story_covers_one_outcome(thread):
    s = story(when=[line("they choose the saved card", "saved cards at checkout"),
                    line("they delete the saved card", "saved cards at checkout")],
              then=[line("payment is taken with the saved card", "saved cards at checkout"),
                    line("the card is removed", "saved cards at checkout")])
    drafts = agent([s]).story_from_thread(thread, FINDING)
    assert len(drafts) == 2 and all(len(d["when"]) == 1 for d in drafts)
    assert len({d["dedupe_key"] for d in drafts}) == 2


def test_spec11_story_with_nothing_grounded_is_not_drafted(thread, audit):
    s = story(when=[line("x", "")], then=[line("y", "")])
    assert agent([s], audit=audit).story_from_thread(thread, FINDING) == []
    assert read_audit(audit)[-1]["action"] == "no_draft"


def test_spec11_draft_is_logged(thread, audit):
    agent([story()], audit=audit).story_from_thread(thread, FINDING)
    assert read_audit(audit)[-1]["action"] == "drafted"
