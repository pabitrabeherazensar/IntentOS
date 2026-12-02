import json
import re

import pytest

from conftest import ROOT, read_audit
from sentinel import env, hook
from sentinel.assistant import Assistant
from sentinel.executor import Executor
from sentinel.guardrails.killswitch import ActionBlocked
from sentinel.llm.fake import FakeLLM
from sentinel.owner import Owner
from sentinel.plugin_service import PluginService
from sentinel.queue import Queue
from sentinel.runtime import Pipeline, build_llm
from test_orchestrator import model

DATA = ROOT / "data" / "synthetic"
PLUGIN = ROOT / "plugin"
RAW = ["Priya", "Natarajan", "@example.com"]
STORY_TEXT = ("We agreed to support saved cards at checkout so customers do not retype details. "
              "Contact Priya Natarajan (priya.natarajan@example.com).")


def build(tmp_path, cfg_dir, audit, tracker, user="os-user-1"):
    fake = FakeLLM(reply_fn=model)
    llm = build_llm(fake, "demo", "plugin-1", audit, cfg_dir)
    q = Queue(tmp_path / "q.json")
    pipe = Pipeline(llm, "demo", audit, q, DATA, cfg_dir, evidence_dir=tmp_path / "ev")
    a = Assistant(pipe, q, audit, "demo", evidence_dir=tmp_path / "ev", session="p1")
    owner = Owner(q, Executor(tracker, audit, cfg_dir), "demo")
    return PluginService(a, owner, q, audit, "demo", cfg_dir, user=user), fake, q


@pytest.fixture
def svc(tmp_path, write_cfg, cfg_dir, audit, tracker):
    write_cfg()
    s, fake, q = build(tmp_path, cfg_dir, audit, tracker)
    return s, fake, q, audit, tracker, tmp_path


def write_story(tmp_path, text=STORY_TEXT):
    p = tmp_path / "thread.txt"
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_spec13_plugin_manifests_are_valid():
    plugin = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert plugin["name"] == "sentinel" and plugin["description"] and plugin["version"]
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    assert [p["name"] for p in market["plugins"]] == ["sentinel"]
    assert market["plugins"][0]["source"] == "./plugin"
    mcp = json.loads((PLUGIN / ".mcp.json").read_text(encoding="utf-8"))
    servers = mcp.get("mcpServers", mcp)
    assert "sentinel" in servers and servers["sentinel"]["command"]
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    assert {"PreToolUse", "UserPromptSubmit"} <= set(hooks.get("hooks", hooks))
    files = list((PLUGIN / "commands").glob("*.md")) + list((PLUGIN / "skills").glob("*/SKILL.md"))
    assert len(files) >= 7
    for f in files:
        head = f.read_text(encoding="utf-8").split("---")
        assert len(head) >= 3 and "description:" in head[1], f.name


def test_spec13_draft_story_masks_file_before_model(svc):
    s, fake, q, audit, tracker, tmp = svc
    r = s.draft_story(write_story(tmp))
    assert r["status"] == "draft" and r["drafts"][0]["kind"] == "story"
    assert not any(x in p for x in RAW for p in fake.prompts)
    assert not any(x in json.dumps(r) for x in RAW)  # what goes back to Claude Code is masked too
    assert not any(x in (tmp / "audit.jsonl").read_text(encoding="utf-8") for x in RAW)
    assert q.all() == [] and tracker.issues == []


def test_spec13_draft_bug_from_run_file(svc):
    s, fake, q, audit, tracker, tmp = svc
    run = DATA / "runs" / "R-001.json"
    r = s.draft_bug(str(run), str(DATA / "runs" / "screenshots" / "R-001.png"),
                    log_path=str(write_log(tmp)))
    assert r["status"] == "draft" and r["drafts"][0]["kind"] == "bug"
    assert tracker.issues == []


def write_log(tmp):
    p = tmp / "run.log"
    p.write_text("login for priya.natarajan@example.com returned HTTP 500", encoding="utf-8")
    return p


def test_spec13_passed_run_gives_no_bug(svc):
    s, *_ = svc
    r = s.draft_bug(str(DATA / "runs" / "R-009.json"))
    assert r["status"] == "no_bug" and r["drafts"] == []


def test_spec13_vague_input_asks_not_invents(svc):
    s, fake, q, audit, tracker, tmp = svc
    r = s.draft_story(write_story(tmp, "make the app better"))
    assert r["status"] == "needs_info" and r["drafts"] == [] and "?" in r["message"]
    missing = s.draft_story(str(tmp / "nope.txt"))
    assert missing["status"] == "invalid" and "Traceback" not in missing["message"]


def test_spec13_submit_queues_pending_without_tracker_write(svc):
    s, fake, q, audit, tracker, tmp = svc
    d = s.draft_story(write_story(tmp))["drafts"][0]
    item_id = s.submit_draft(d["draft_id"])
    item = q.get(item_id)
    assert item["status"] == "pending" and item["requested_by"] == "os-user-1"
    assert tracker.issues == []
    assert s.list_queue()[0]["item_id"] == item_id
    with pytest.raises(ValueError):
        s.submit_draft("D-unknown")


def test_spec13_approve_uses_os_user_not_model_name(svc):
    s, fake, q, audit, tracker, tmp = svc
    d = s.draft_story(write_story(tmp))["drafts"][0]
    item_id = s.submit_draft(d["draft_id"])
    res = s.approve(item_id)  # no approver argument exists
    assert res["status"] == "created" and len(tracker.issues) == 1
    entry = [e for e in read_audit(audit) if e.get("action") == "approved"][-1]
    assert entry["decision"]["by"] == "os-user-1"
    with pytest.raises(TypeError):
        s.approve(item_id, approver="someone-else")


def test_spec13_approve_blocked_when_kill_switch_on(tmp_path, write_cfg, cfg_dir, audit, tracker):
    write_cfg(kill_switch=True)
    s, fake, q = build(tmp_path, cfg_dir, audit, tracker)
    assert s.kill_switch_status()["kill_switch"] is True
    d = s.draft_story(write_story(tmp_path))["drafts"][0]  # drafting still works (not a tracker action)
    item_id = s.submit_draft(d["draft_id"])
    with pytest.raises(ActionBlocked):
        s.approve(item_id)
    assert tracker.issues == []
    decision, reason = hook.approve_decision("demo", cfg_dir)
    assert decision == "deny" and "kill switch" in reason.lower()


def test_spec13_approve_hook_asks_a_person_when_switch_is_off(write_cfg, cfg_dir):
    write_cfg()
    decision, _ = hook.approve_decision("demo", cfg_dir)
    assert decision == "ask"


def test_spec13_shipped_config_does_not_allowlist_approve():
    for f in PLUGIN.rglob("*"):
        if not f.is_file():
            continue
        text = f.read_text(encoding="utf-8", errors="ignore")
        if f.name == "settings.json" or "allowed-tools" in text:
            for line in text.splitlines():
                if "allow" in line.lower():
                    assert "approve" not in line.lower(), f"{f}: {line}"
    assert not (PLUGIN / "settings.json").exists() or "approve" not in (PLUGIN / "settings.json").read_text()


@pytest.mark.parametrize("prompt", ["mail priya.natarajan@example.com about it", "Priya Natarajan said yes",
                                    "the Northwind Traders contract", "Tom Becker asked for it"])
def test_spec13_prompt_hook_blocks_email_and_deny_list_names(prompt):
    reason = hook.check_prompt(prompt)
    assert reason and "file" in reason.lower()


def test_spec13_prompt_hook_lets_clean_prompts_through():
    assert hook.check_prompt("/sentinel-story notes/thread.txt") is None
    assert hook.check_prompt("draft a story from the saved cards discussion file") is None


def test_spec13_sentinel_home_override_and_default_unchanged(tmp_path, monkeypatch):
    monkeypatch.delenv("SENTINEL_HOME", raising=False)
    monkeypatch.delenv("SENTINEL_QUEUE", raising=False)
    monkeypatch.delenv("SENTINEL_AUDIT", raising=False)
    assert env.data_dir() == ROOT / "data" / "synthetic"
    assert env.config_dir() is None
    assert env.paths()[0] == ROOT / "audit" / "queue.json"
    monkeypatch.setenv("SENTINEL_HOME", str(tmp_path))
    assert env.data_dir() == tmp_path / "baseline"
    assert env.config_dir() == tmp_path / "config"
    q, a = env.paths()
    assert q == tmp_path / "audit" / "queue.json" and a == tmp_path / "audit" / "audit.jsonl"


def test_spec13_hook_module_does_not_import_presidio():
    import subprocess
    import sys
    out = subprocess.run([sys.executable, "-c",
                          "import sys; import sentinel.hook; print('presidio_analyzer' in sys.modules)"],
                         capture_output=True, text=True, check=True).stdout.strip()
    assert out == "False"  # the prompt hook runs on every prompt, so it must stay light


def test_spec13_no_secret_in_plugin_files():
    pat = re.compile(r"(ghp_|github_pat_|sk-[A-Za-z0-9]{10,}|Bearer\s+[A-Za-z0-9]{20,})")
    for f in PLUGIN.rglob("*"):
        if f.is_file():
            assert not pat.search(f.read_text(encoding="utf-8", errors="ignore")), f


def test_spec13_init_scaffolds_safely_and_never_overwrites(tmp_path):
    from sentinel.config import load_project
    from sentinel.scaffold import init_project
    made = init_project(tmp_path)
    assert made and (tmp_path / ".sentinel" / "config" / "project.yaml").exists()
    assert load_project("project", tmp_path / ".sentinel" / "config")["kill_switch"] is True  # safe by default
    (tmp_path / ".sentinel" / "baseline" / "sow.json").write_text("{}", encoding="utf-8")
    assert init_project(tmp_path) == []
    assert (tmp_path / ".sentinel" / "baseline" / "sow.json").read_text(encoding="utf-8") == "{}"


def test_spec13_empty_baseline_starts_and_retrieves_nothing(tmp_path):
    from sentinel.context.baseline import Baseline
    from sentinel.context.retrieval import Retriever
    r = Retriever(Baseline([]))  # a freshly scaffolded project has no clauses yet
    assert r.top_k("saved cards at checkout") == []
