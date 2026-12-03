import copy
import json
from datetime import datetime, timezone

import pytest

from conftest import ROOT, read_audit
from graph_fakes import (CFG, CHECK_ROUTES, MAIL_ROUTES, STORY, TEAMS_ROUTES, FakeGraph)
from sentinel.assistant import Assistant
from sentinel.executor import Executor
from sentinel.graph_cli import run_check
from sentinel.llm.fake import FakeLLM
from sentinel.owner import Owner
from sentinel.plugin_service import PluginService
from sentinel.queue import Queue
from sentinel.runtime import Pipeline, build_llm
from sentinel.sources.config import SourceConfigError, SourceSetup, validate
from sentinel.sources.graph_auth import AuthRequired, GraphAuth
from sentinel.sources.graph_client import GraphClient, GraphError
from sentinel.sources.outlook import OutlookMailSource
from sentinel.sources.sync import Sync
from sentinel.sources.teams import TeamsChannelSource
from test_orchestrator import model

DATA = ROOT / "data" / "synthetic"
SINCE = datetime(2026, 11, 25, tzinfo=timezone.utc)
NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)  # fixed clock, so the tests never age out
RAW = ["Priya", "Natarajan", "@example.com", "Tom Becker", "Northwind", "Elena Rossi"]


def client_for(routes, **kw):
    g = FakeGraph(routes)
    return GraphClient(lambda: "token", session=g, sleep=kw.get("sleep", lambda s: None)), g


def all_routes():
    return {**TEAMS_ROUTES, **MAIL_ROUTES}


def test_spec14_teams_messages_become_threads_with_replies_and_links():
    c, g = client_for(all_routes())
    threads = list(TeamsChannelSource(c, CFG["teams"], SINCE).threads())
    assert len(threads) == 1
    t = threads[0]
    assert t["source"] == "teams" and t["thread_id"] == "teams:C1:m1" and t["last_id"] == "r1"
    assert t["link"] == "https://teams.microsoft.com/l/message/C1/m1"
    assert "saved cards at checkout" in t["text"] and "Tom Becker will confirm" in t["text"]
    assert "Elena Rossi" not in t["text"]  # authors are never read into the text (RAI-1)
    assert "/teams/T1/channels/C1/messages/m0/replies" not in g.calls  # outside the lookback window


def test_spec14_system_and_deleted_messages_are_skipped_and_html_stripped():
    c, g = client_for(all_routes())
    t = next(TeamsChannelSource(c, CFG["teams"], SINCE).threads())
    assert "<p>" not in t["text"] and "<at" not in t["text"] and "oops" not in t["text"]
    assert not any("/m2/" in x or "/m3/" in x for x in g.calls)


def test_spec14_mail_groups_by_conversation_and_trims_quoted_replies():
    c, g = client_for(all_routes())
    threads = {t["thread_id"]: t for t in OutlookMailSource(c, "project-inbox@example.com", "Inbox", SINCE).threads()}
    assert set(threads) == {"mail:AAQk1", "mail:AAQk2"}
    t = threads["mail:AAQk1"]
    assert t["source"] == "outlook" and t["last_id"] == "e2" and t["link"].endswith("/e1")
    assert "saved cards at checkout" in t["text"] and "Agreed." in t["text"]
    for gone in ("QUOTED-OLD-TEXT", "QUOTED-REPLY-TEXT", "Sent: Monday"):
        assert gone not in t["text"]


def test_spec14_only_get_requests_are_ever_made():
    c, g = client_for(all_routes())
    list(TeamsChannelSource(c, CFG["teams"], SINCE).threads())
    list(OutlookMailSource(c, "project-inbox@example.com", "Inbox", SINCE).threads())
    assert g.calls  # the fake raises AssertionError on post, put, patch and delete
    assert not any(hasattr(GraphClient, m) for m in ("post", "put", "patch", "delete"))


def test_spec14_paging_and_throttle_retry():
    sleeps = []
    next_url = "https://graph.microsoft.com/v1.0/things?$skiptoken=abc"
    c, g = client_for({
        "/things": [(429, {"error": {"code": "TooManyRequests"}}, {"Retry-After": "2"}),
                    {"value": [1, 2], "@odata.nextLink": next_url}],
        "/things?$skiptoken=abc": {"value": [3]},
    }, sleep=sleeps.append)
    assert list(c.pages("/things")) == [1, 2, 3]
    assert sleeps == [2]
    for status, text in ((401, "sentinel-graph-login"), (403, "consent"), (404, "IDs")):
        c2, _ = client_for({"/x": (status, {"error": {"code": "E"}}, {})})
        exc = AuthRequired if status == 401 else GraphError
        with pytest.raises(exc, match=text):
            c2.get("/x")


@pytest.mark.parametrize("change,needle", [
    (lambda c: c["teams"].append({"team_id": "*", "channel_id": "C2"}), "wildcard"),
    (lambda c: c["teams"].append({"team_id": "T2", "channel_id": ""}), "channel_id"),
    (lambda c: c["teams"].append({"chat_id": "19:abc@thread.v2"}), "chat"),
    (lambda c: c["mail"].update(mailbox="*"), "mailbox"),
    (lambda c: c["mail"].update(mailbox="not-an-address"), "mailbox"),
    (lambda c: c.update(tenant_id=""), "tenant_id"),
    (lambda c: c.update(client_id=""), "client_id"),
    (lambda c: c.update(teams=[], mail={}), "at least one"),
    (lambda c: c.update(lookback_days=400), "lookback_days"),
])
def test_spec14_config_rejects_wildcards_chats_and_missing_ids(change, needle):
    cfg = copy.deepcopy(CFG)
    change(cfg)
    with pytest.raises(SourceConfigError, match=needle):
        validate(cfg)
    assert validate(copy.deepcopy(CFG))["max_threads"] == 10


def test_spec14_personal_mailbox_is_refused():
    cfg = copy.deepcopy(CFG)
    cfg["mail"]["mailbox"] = "anna@example.com"  # the signed-in user's own mailbox (DAT-3)
    c, _ = client_for(all_routes())
    with pytest.raises(SourceConfigError, match="personal"):
        SourceSetup(cfg, client=c).build(now=SINCE)


def test_spec14_sources_are_off_by_default():
    for cfg in (None, {}, {"enabled": False, **{k: v for k, v in CFG.items() if k != "enabled"}}):
        c, g = client_for(all_routes())
        with pytest.raises(SourceConfigError, match="not enabled"):
            SourceSetup(cfg, client=c).build()
        assert g.calls == []


# ---- sync -------------------------------------------------------------------------------------
def build_service(tmp_path, cfg_dir, audit, tracker, routes=None, max_threads=10, cfg=None):
    fake = FakeLLM(reply_fn=model)
    llm = build_llm(fake, "demo", "sync-1", audit, cfg_dir)
    q = Queue(tmp_path / "q.json")
    pipe = Pipeline(llm, "demo", audit, q, DATA, cfg_dir, evidence_dir=tmp_path / "ev")
    a = Assistant(pipe, q, audit, "demo", evidence_dir=tmp_path / "ev", session="s1")
    cfg = {**(cfg or copy.deepcopy(CFG)), "max_threads": max_threads}
    c, g = client_for(routes or all_routes())
    owner = Owner(q, Executor(tracker, audit, cfg_dir), "demo")
    svc = PluginService(a, owner, q, audit, "demo", cfg_dir, user="os-user-1",
                        sources=SourceSetup(cfg, client=c, clock=lambda: NOW), state_path=tmp_path / "sync_state.json")
    return svc, fake, q, g


@pytest.fixture
def env(tmp_path, write_cfg, cfg_dir, audit, tracker):
    write_cfg()
    return (*build_service(tmp_path, cfg_dir, audit, tracker), audit, tracker, tmp_path)


def test_spec14_sync_masks_before_model_and_returns_no_raw_text(env):
    svc, fake, q, g, audit, tracker, tmp = env
    res = svc.sync_sources()
    assert res["status"] == "done" and res["processed"] >= 1
    drafts = [d for r in res["results"] for d in r["drafts"]]
    assert drafts and all(d["kind"] == "story" and "AI-generated" in d["labels"] for d in drafts)
    assert not any(x in p for x in RAW for p in fake.prompts)  # masked before any model
    assert not any(x in json.dumps(res) for x in RAW)  # and nothing raw goes back to Claude Code
    assert q.all() == [] and tracker.issues == []  # a sync drafts only; nothing is queued or created
    qid = svc.submit_draft(drafts[0]["draft_id"])  # drafts from a sync work with the normal flow
    assert q.get(qid)["status"] == "pending"


def test_spec14_sync_state_and_audit_hold_no_text(env):
    svc, fake, q, g, audit, tracker, tmp = env
    svc.sync_sources()
    stored = (tmp / "sync_state.json").read_text(encoding="utf-8") + (tmp / "audit.jsonl").read_text(encoding="utf-8")
    assert not any(x in stored for x in RAW)
    state = json.loads((tmp / "sync_state.json").read_text(encoding="utf-8"))
    assert state["seen"]["teams:C1:m1"] == "r1"
    assert any(e.get("action") == "source_sync" for e in read_audit(audit))


class FakeSource:
    def __init__(self, n, text=STORY):
        self.n, self.text = n, text

    def threads(self):
        for i in range(self.n):
            yield {"source": "teams", "thread_id": f"t{i}", "last_id": f"l{i}",
                   "link": f"https://teams.example/{i}", "text": self.text}


def sync_for(tmp_path, cfg_dir, audit, tracker, sources, max_threads=10):
    svc, fake, q, g = build_service(tmp_path, cfg_dir, audit, tracker)
    return Sync(sources, svc.assistant, audit, tmp_path / "state.json", "demo", "os-user-1", max_threads), svc


def test_spec14_sync_skips_seen_threads_and_respects_max_threads(tmp_path, write_cfg, cfg_dir, audit, tracker):
    write_cfg()
    s, _ = sync_for(tmp_path, cfg_dir, audit, tracker, [FakeSource(5)], max_threads=2)
    r1 = s.run()
    assert r1["processed"] == 2 and r1["capped"] is True
    r2 = s.run()
    assert r2["skipped_seen"] == 2 and r2["processed"] == 2  # the next two; the first two are not repeated
    r3 = s.run()
    assert r3["skipped_seen"] == 4 and r3["processed"] == 1 and r3["capped"] is False


def test_spec14_sync_stops_when_budget_pauses(tmp_path, write_cfg, cfg_dir, audit, tracker):
    write_cfg(max_calls=1)
    s, _ = sync_for(tmp_path, cfg_dir, audit, tracker, [FakeSource(3)])
    r = s.run()
    assert r["paused"] is True and r["processed"] == 0
    assert "confirm" in r["message"].lower() or "budget" in r["message"].lower()
    assert not (tmp_path / "state.json").exists() or json.loads(
        (tmp_path / "state.json").read_text(encoding="utf-8"))["seen"] == {}


# ---- login and check ----------------------------------------------------------------------------
class FakeApp:
    def __init__(self, accounts=(), result=None):
        self._accounts, self._result = list(accounts), result

    def get_accounts(self):
        return self._accounts

    def acquire_token_silent(self, scopes, account):
        return self._result


def test_spec14_missing_login_gives_plain_message_not_a_prompt(tmp_path, write_cfg, cfg_dir, audit, tracker):
    with pytest.raises(AuthRequired, match="sentinel-graph-login"):
        GraphAuth("t", "c", tmp_path / "cache.bin", app=FakeApp()).token()
    with pytest.raises(AuthRequired, match="sentinel-graph-login"):
        GraphAuth("t", "c", tmp_path / "cache.bin", app=FakeApp([{"u": 1}], result=None)).token()
    assert GraphAuth("t", "c", tmp_path / "cache.bin",
                     app=FakeApp([{"u": 1}], {"access_token": "abc"})).token() == "abc"
    write_cfg()
    svc, *_ = build_service(tmp_path, cfg_dir, audit, tracker)
    auth = GraphAuth("t", "c", tmp_path / "cache.bin", app=FakeApp())
    svc.sources = SourceSetup(CFG, auth=auth, client=GraphClient(auth.token, session=FakeGraph({})), clock=lambda: NOW)
    res = svc.sync_sources()
    assert res["status"] == "error" and "sentinel-graph-login" in res["message"]


def test_spec14_check_lists_teams_channels_and_reports_each_source(capsys):
    c, g = client_for({**all_routes(), **CHECK_ROUTES})
    out = []
    results = run_check(SourceSetup(CFG, client=c), c, out=out.append)
    text = "\n".join(out)
    for needle in ("T1", "C1", "Project Alpha", "General", "anna@example.com"):
        assert needle in text
    assert "saved cards" not in text  # names and ids only, never message text
    assert [ok for _, ok, _ in results] == [True, True]  # one channel, one mailbox
    routes = {**all_routes(), **CHECK_ROUTES,
              "/teams/T1/channels/C1/messages": (403, {"error": {"code": "Forbidden"}}, {})}
    c2, _ = client_for(routes)
    bad = run_check(SourceSetup(CFG, client=c2), c2, out=lambda s: None)
    assert bad[0][1] is False and "consent" in bad[0][2].lower()


def test_spec14_no_secret_in_scaffold(tmp_path):
    from sentinel.config import load_project
    from sentinel.scaffold import init_project
    init_project(tmp_path)
    cfg = load_project("project", tmp_path / ".sentinel" / "config")
    assert cfg["sources"]["enabled"] is False
    text = (tmp_path / ".sentinel" / "config" / "project.yaml").read_text(encoding="utf-8").lower()
    assert "secret" not in text and "password" not in text


def test_spec14_status_before_setup_is_plain_not_a_crash(tmp_path):
    from sentinel.config import load_project
    from sentinel.scaffold import init_project
    init_project(tmp_path)
    cfg = load_project("project", tmp_path / ".sentinel" / "config")["sources"]
    auth = GraphAuth(cfg["tenant_id"], cfg["client_id"], tmp_path / "cache.bin")  # real MSAL path, empty IDs
    st = SourceSetup(cfg, auth=auth, client=GraphClient(auth.token)).status()
    assert st["enabled"] is False and st["problems"] and all("Traceback" not in p for p in st["problems"])
    with pytest.raises(AuthRequired, match="tenant_id"):
        auth.token()
