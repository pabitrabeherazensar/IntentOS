import json

import pytest

from conftest import ROOT, read_audit
from sentinel.assistant import Assistant
from sentinel.llm.fake import FakeLLM
from sentinel.queue import Queue
from sentinel.runtime import Pipeline, build_llm
from test_orchestrator import model

DATA = ROOT / "data" / "synthetic"
RAW = ["Priya", "Natarajan", "@example.com"]
STORY_TEXT = ("We agreed to support saved cards at checkout so customers do not retype details. "
              "Contact Priya Natarajan (priya.natarajan@example.com).")


@pytest.fixture
def parts(tmp_path, write_cfg, cfg_dir, audit):
    write_cfg()
    fake = FakeLLM(reply_fn=model)
    llm = build_llm(fake, "demo", "chat-1", audit, cfg_dir)
    q = Queue(tmp_path / "q.json")
    pipe = Pipeline(llm, "demo", audit, q, DATA, cfg_dir, evidence_dir=tmp_path / "ev")
    a = Assistant(pipe, q, audit, "demo", evidence_dir=tmp_path / "ev", session="s1")
    return a, q, audit, fake, tmp_path


def run_bytes(rid):
    return (DATA / "runs" / f"{rid}.json").read_bytes()


def test_spec12_pasted_text_is_masked_and_becomes_story_draft(parts):
    a, q, audit, fake, tmp = parts
    r = a.story_from_text("pm-anna", STORY_TEXT)
    assert r.status == "draft" and len(r.drafts) == 1
    d = r.drafts[0]
    assert d["kind"] == "story" and "AI-generated" in d["labels"] and d["source_refs"]
    assert d["given"] and d["when"] and d["then"]
    assert not any(x in p for x in RAW for p in fake.prompts)  # masked before any model
    stored = (tmp / "audit.jsonl").read_text(encoding="utf-8") + json.dumps(d)
    assert not any(x in stored for x in RAW)  # and before audit and storage
    assert q.all() == []  # nothing queued, nothing written until the user sends it


def test_spec12_vague_request_asks_instead_of_inventing(parts):
    a, q, audit, *_ = parts
    r = a.story_from_text("pm-anna", "make the app better")
    assert r.status == "needs_info" and r.drafts == []
    assert "?" in r.message
    assert q.all() == []


def test_spec12_failed_run_becomes_bug_draft(parts):
    a, q, *_ = parts
    r = a.bug_from_run_file("ba-raj", run_bytes("R-001"), screenshot=(DATA / "runs" / "screenshots" / "R-001.png").read_bytes(),
                            log_text="login for priya.natarajan@example.com returned HTTP 500")
    assert r.status == "draft"
    d = r.drafts[0]
    assert d["kind"] == "bug" and d["severity"] and d["actual"] and len(d["evidence"]) == 2
    log = open([e for e in d["evidence"] if e.endswith(".log")][0], encoding="utf-8").read()
    assert "@example.com" not in log


def test_spec12_passed_run_gives_no_bug(parts):
    a, *_ = parts
    r = a.bug_from_run_file("ba-raj", run_bytes("R-009"))
    assert r.status == "no_bug" and "passed" in r.message.lower() and r.drafts == []


@pytest.mark.parametrize("raw", [b"not json", b'{"hello": 1}', b"x" * 2_000_000])
def test_spec12_invalid_run_file_is_rejected_plainly(parts, raw):
    a, *_ = parts
    r = a.bug_from_run_file("ba-raj", raw)
    assert r.status == "invalid" and r.message and "Traceback" not in r.message


def test_spec12_failed_run_without_screenshot_or_log_is_not_drafted(parts):
    a, *_ = parts
    run = json.loads(run_bytes("R-001"))
    run.update(screenshot=None, log=None)
    r = a.bug_from_run_file("ba-raj", json.dumps(run).encode())
    assert r.status == "invalid" and "screenshot" in r.message.lower()


def test_spec12_send_queues_pending_without_tracker_write(parts):
    a, q, audit, *_ = parts
    d = a.story_from_text("pm-anna", STORY_TEXT).drafts[0]
    item_id = a.submit("pm-anna", d)
    item = q.get(item_id)
    assert item["status"] == "pending" and item["requested_by"] == "pm-anna" and item["source"] == "assistant"
    assert item["draft"]["approval"]["status"] == "pending"
    assert not hasattr(a, "tracker") and not hasattr(a, "executor")
    e = read_audit(audit)[-1]
    assert e["spec"] == "SPEC-12" and e["action"] == "assistant_submit" and e["requested_by"] == "pm-anna"


def test_spec12_edit_before_send_is_logged(parts):
    a, q, audit, *_ = parts
    d = a.story_from_text("pm-anna", STORY_TEXT).drafts[0]
    d2 = a.edit("pm-anna", d, {"title": "Pay with a saved card"})
    assert d2["title"] == "Pay with a saved card"
    e = read_audit(audit)[-1]
    assert e["action"] == "assistant_edit" and e["fields"] == ["title"] and e["by"] == "pm-anna"
    with pytest.raises(ValueError):
        a.edit("pm-anna", d, {"approval": {"status": "approved", "approver": "x", "at": "now"}})
    with pytest.raises(ValueError):
        a.edit("pm-anna", d, {"title": "x"})  # too short, fails the draft schema


def test_spec12_budget_cap_pauses_and_needs_human_ok(tmp_path, write_cfg, cfg_dir, audit):
    write_cfg(max_calls=1)
    llm = build_llm(FakeLLM(reply_fn=model), "demo", "chat-2", audit, cfg_dir)
    q = Queue(tmp_path / "q.json")
    pipe = Pipeline(llm, "demo", audit, q, DATA, cfg_dir, evidence_dir=tmp_path / "ev")
    a = Assistant(pipe, q, audit, "demo", evidence_dir=tmp_path / "ev", session="s2")
    r = a.story_from_text("pm-anna", STORY_TEXT)
    assert r.status == "paused" and "confirm" in r.message.lower()
    with pytest.raises(ValueError):
        a.resume("pm-anna", human_ok=False)
    a.resume("pm-anna", human_ok=True, extra_calls=10)
    assert a.story_from_text("pm-anna", STORY_TEXT).status == "draft"


def test_spec12_page_renders(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("SENTINEL_QUEUE", str(tmp_path / "q.json"))
    monkeypatch.setenv("SENTINEL_AUDIT", str(tmp_path / "a.jsonl"))
    monkeypatch.setenv("SENTINEL_TRACKER", "fake")
    for page in ("assistant.py", "home.py"):
        at = AppTest.from_file(str(ROOT / "app" / page), default_timeout=60).run()
        assert not at.exception, page


def test_spec12_page_story_flow_end_to_end(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("SENTINEL_QUEUE", str(tmp_path / "q.json"))
    monkeypatch.setenv("SENTINEL_AUDIT", str(tmp_path / "a.jsonl"))
    monkeypatch.setenv("SENTINEL_TRACKER", "fake")
    at = AppTest.from_file(str(ROOT / "app" / "assistant.py"), default_timeout=60).run()
    at.sidebar.text_input(key="user_name").set_value("Anna (PM)").run()
    at.text_area[0].set_value(STORY_TEXT)
    next(b for b in at.button if b.label == "Draft story").click().run()
    assert not at.exception and any("draft" in s.value.lower() for s in at.success)
    next(b for b in at.button if b.label == "Send for approval").click().run()
    assert any("Sent to the owner" in s.value for s in at.success)
    q = Queue(tmp_path / "q.json")
    assert q.pending()[0]["requested_by"] == "Anna (PM)"
    stored = (tmp_path / "a.jsonl").read_text(encoding="utf-8") + (tmp_path / "q.json").read_text(encoding="utf-8")
    assert not any(x in stored for x in RAW)
