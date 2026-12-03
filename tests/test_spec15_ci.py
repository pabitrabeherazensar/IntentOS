import copy
import json
import re

import pytest
import yaml

from ci_fakes import (ADO_ROUTES, CFG_ADO, CFG_GH, CFG_JK, GH_ROUTES, JK_ROUTES, JUNIT, NOW, PNG, RESULT_ZIP,
                      FakeHTTP, make_zip)
from conftest import ROOT, make_draft, read_audit
from sentinel.assistant import Assistant
from sentinel.ci.bundle import BundleError, read_zip
from sentinel.ci.client import CIClient
from sentinel.ci.config import CIConfigError, CISetup, validate
from sentinel.ci.junit import JUnitError, parse_failures, pick_screenshot
from sentinel.ci_cli import run_check
from sentinel.executor import Executor
from sentinel.llm.fake import FakeLLM
from sentinel.owner import Owner
from sentinel.plugin_service import PluginService
from sentinel.queue import Queue
from sentinel.runtime import Pipeline, build_llm
from sentinel.trackers.fake import FakeTracker
from sentinel.trackers.github_issues import GitHubIssuesTracker
from test_orchestrator import model

DATA = ROOT / "data" / "synthetic"
RAW = ["Priya", "Natarajan", "@example.com"]
TOKEN = {"SENTINEL_CI_TOKEN": "tok-ABC123-secret-value", "SENTINEL_CI_USER": "svc-sentinel"}


def setup_for(cfg, routes, env=None):
    http = FakeHTTP(routes)
    return CISetup(cfg, env=env if env is not None else TOKEN, session=http, clock=lambda: NOW), http


def bundles(cfg, routes):
    s, http = setup_for(cfg, routes)
    provider, opts = s.build()
    return list(provider.failed_runs(opts["since"], opts["max_runs"])), http


# ---- JUnit ---------------------------------------------------------------------------------------
def test_spec15_junit_failure_becomes_run_result_that_validates():
    from sentinel.guardrails.schema_check import validate as schema_validate
    cases = parse_failures(JUNIT, "CI", "gh-101")
    c = next(c for c in cases if c["test_id"] == "shop.LoginTest.test_login")
    run = {**c["run"], "screenshot": None, "log": None}
    schema_validate(run, "run-result.v1.json")
    assert run["status"] == "failed" and run["run_id"].startswith("gh-101")
    assert run["environment"] == "CI" and run["actual"] == "expected:<200> but was:<500>"
    assert "stack" not in run["actual"].lower() and "AssertionError" in c["log_text"]


def test_spec15_junit_skips_passed_and_skipped_and_parses_expected_actual():
    cases = parse_failures(JUNIT, "CI", "gh-101")
    assert [c["test_id"] for c in cases] == ["shop.LoginTest.test_login", "shop.CartTest.test_total"]
    login, total = cases
    assert "200" in login["run"]["expected"]
    assert total["run"]["expected"].startswith("The test passes") or "passes" in total["run"]["expected"]
    assert total["run"]["actual"] == "NullPointerException at Cart.total"


def test_spec15_junit_rejects_doctype_and_oversized_files():
    evil = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><testsuite><testcase name="n"/></testsuite>'
    with pytest.raises(JUnitError, match="DOCTYPE|entity"):
        parse_failures(evil, "CI", "r")
    with pytest.raises(JUnitError, match="large"):
        parse_failures(b"<testsuite>" + b"x" * 6_000_000 + b"</testsuite>", "CI", "r")
    with pytest.raises(JUnitError, match="not valid"):
        parse_failures(b"not xml at all", "CI", "r")


def test_spec15_steps_come_from_output_or_fall_back_to_test_name():
    login, total = parse_failures(JUNIT, "CI", "gh-101")
    assert login["run"]["steps"] == ["open the login page", "enter the user priya.natarajan@example.com",
                                     "press sign in"] or len(login["run"]["steps"]) == 3
    assert login["run"]["failed_step"] == 3
    assert total["run"]["steps"] == ["shop.CartTest.test_total"] and total["run"]["failed_step"] == 1


def test_spec15_screenshot_matched_by_attachment_marker_or_name():
    login, total = parse_failures(JUNIT, "CI", "gh-101")
    assert pick_screenshot(login, {"login-failure.png": PNG, "other.png": b"x"}) == PNG  # [[ATTACHMENT|...]] marker
    assert pick_screenshot(total, {"test_total.png": PNG}) == PNG  # by test name
    assert pick_screenshot(total, {"unrelated.png": PNG}) is None  # never guess


# ---- bundles and providers -----------------------------------------------------------------------
def test_spec15_zip_reading_is_in_memory_capped_and_filtered():
    files = read_zip(RESULT_ZIP)
    assert set(files) == {"TEST-checkout.xml", "login-failure.png", "notes.log"}  # .exe dropped, names are basenames
    with pytest.raises(BundleError, match="too many"):
        read_zip(make_zip({f"a{i}.txt": b"x" for i in range(5)}), max_members=3)
    with pytest.raises(BundleError, match="large"):
        read_zip(make_zip({"big.txt": b"x" * 100}), max_member_bytes=10)
    with pytest.raises(BundleError, match="valid"):
        read_zip(b"not a zip")


def check_bundle(b, run_id, env_hint=None):
    assert b.run_id == run_id and b.link.startswith("https://")
    assert len(b.junit) == 1 and b.junit[0] == JUNIT
    assert b.files["login-failure.png"] == PNG and "run.exe" not in b.files


def test_spec15_github_actions_reads_failed_runs_artifacts_and_logs():
    out, http = bundles(CFG_GH, GH_ROUTES)
    assert len(out) == 1
    check_bundle(out[0], "gh-101")
    assert "step failed" in out[0].log_text
    assert not any("/artifacts/8/" in c for c in http.calls)  # only the configured artifact is downloaded
    assert http.headers_seen[0]["Authorization"] == "Bearer tok-ABC123-secret-value"


def test_spec15_azure_devops_reads_failed_builds_and_artifacts():
    out, http = bundles(CFG_ADO, ADO_ROUTES)
    check_bundle(out[0], "ado-55")
    assert "step failed" in out[0].log_text
    assert http.headers_seen[0]["Authorization"].startswith("Basic ")


def test_spec15_jenkins_reads_failed_builds_and_artifacts():
    s, http = setup_for(CFG_JK, JK_ROUTES, env={**TOKEN, "SENTINEL_CI_USER": "svc-sentinel"})
    provider, opts = s.build()
    out = list(provider.failed_runs(opts["since"], opts["max_runs"]))
    assert len(out) == 1  # build 6 succeeded
    check_bundle(out[0], "jenkins-shop-tests-7")
    assert "step failed" in out[0].log_text
    assert not any("x.bin" in c for c in http.calls)  # only files under the artifact prefix with allowed types


def write_drop(path, runs=("run1",), junit=JUNIT, png=PNG):
    for r in runs:
        d = path / r
        d.mkdir(parents=True)
        (d / "TEST-checkout.xml").write_bytes(junit)
        (d / "login-failure.png").write_bytes(png)
        (d / "build.log").write_text("build log line", encoding="utf-8")


def test_spec15_folder_provider_reads_junit_and_screenshots(tmp_path):
    write_drop(tmp_path, runs=("run1", "run2"))
    s = CISetup({"enabled": True, "provider": "folder", "folder": {"path": str(tmp_path)}, "lookback_days": 30,
                 "max_runs": 10}, env={}, clock=lambda: NOW)
    provider, opts = s.build()
    out = list(provider.failed_runs(opts["since"], 10))
    assert sorted(b.run_id for b in out) == ["folder-run1", "folder-run2"]
    assert out[0].junit == [JUNIT] and out[0].files["login-failure.png"] == PNG and "build log" in out[0].log_text


def test_spec15_ci_calls_are_get_only():
    assert not any(hasattr(CIClient, m) for m in ("post", "put", "patch", "delete"))
    for cfg, routes in ((CFG_GH, GH_ROUTES), (CFG_ADO, ADO_ROUTES), (CFG_JK, JK_ROUTES)):
        out, http = bundles(cfg, routes)  # FakeHTTP raises AssertionError on any non-GET
        assert out and http.calls


@pytest.mark.parametrize("change,needle", [
    (lambda c: c["github_actions"].update(repo="acme/*"), "wildcard"),
    (lambda c: c["github_actions"].update(repo="noslash"), "repo"),
    (lambda c: c["github_actions"].update(workflow=""), "workflow"),
    (lambda c: c.update(provider="svn"), "provider"),
    (lambda c: c.update(lookback_days=99), "lookback_days"),
    (lambda c: c.update(max_runs=0), "max_runs"),
])
def test_spec15_config_rejects_wildcards_and_missing_ids_and_is_off_by_default(change, needle):
    cfg = copy.deepcopy(CFG_GH)
    change(cfg)
    with pytest.raises(CIConfigError, match=needle):
        validate(cfg)
    ado = copy.deepcopy(CFG_ADO)
    ado["azure_devops"]["pipeline_id"] = 0
    with pytest.raises(CIConfigError, match="pipeline_id"):
        validate(ado)
    jk = copy.deepcopy(CFG_JK)
    jk["jenkins"]["url"] = "ftp://x"
    with pytest.raises(CIConfigError, match="url"):
        validate(jk)
    jk["jenkins"].update(url="https://ci.example.com", job="*")
    with pytest.raises(CIConfigError, match="wildcard"):
        validate(jk)
    for off in (None, {}, {**CFG_GH, "enabled": False}):
        with pytest.raises(CIConfigError, match="not enabled"):
            CISetup(off, env=TOKEN).build()
    with pytest.raises(CIConfigError, match="SENTINEL_CI_TOKEN"):
        CISetup(CFG_GH, env={}, session=FakeHTTP({})).build()
    assert validate(copy.deepcopy(CFG_GH))["max_runs"] == 10


# ---- masking of bug text -------------------------------------------------------------------------
def build_service(tmp_path, cfg_dir, audit, tracker, ci=None, executor_evidence=True):
    fake = FakeLLM(reply_fn=model)
    llm = build_llm(fake, "demo", "ci-1", audit, cfg_dir)
    q = Queue(tmp_path / "q.json")
    ev = tmp_path / "ev"
    pipe = Pipeline(llm, "demo", audit, q, DATA, cfg_dir, evidence_dir=ev)
    a = Assistant(pipe, q, audit, "demo", evidence_dir=ev, session="s1")
    ex = Executor(tracker, audit, cfg_dir, evidence_dir=ev if executor_evidence else None)
    svc = PluginService(a, Owner(q, ex, "demo"), q, audit, "demo", cfg_dir, user="os-user-1", ci=ci,
                        ci_state_path=tmp_path / "ci_state.json")
    return svc, fake, q, ex


def ci_for(cfg, routes, env=None):
    return setup_for(cfg, routes, env)[0]


def test_spec15_bug_text_fields_are_masked_before_draft(tmp_path, write_cfg, cfg_dir, audit, tracker):
    write_cfg()
    svc, fake, q, ex = build_service(tmp_path, cfg_dir, audit, tracker)
    run = json.loads((DATA / "runs" / "R-001.json").read_text(encoding="utf-8"))
    run.update(steps=["open login", "enter priya.natarajan@example.com", "press sign in"], failed_step=3,
               actual="Priya Natarajan got HTTP 500", screenshot=None, log=None)
    r = svc.assistant.bug_from_run_file("os-user-1", json.dumps(run).encode(), PNG, "log line")
    assert r.status == "draft"
    stored = json.dumps(r.drafts) + (tmp_path / "audit.jsonl").read_text(encoding="utf-8")
    assert not any(x in stored for x in RAW)
    assert not any(x in p for x in RAW for p in fake.prompts)


# ---- sync ----------------------------------------------------------------------------------------
@pytest.fixture
def env(tmp_path, write_cfg, cfg_dir, audit):
    write_cfg()
    tracker = FakeTracker()
    svc, fake, q, ex = build_service(tmp_path, cfg_dir, audit, tracker, ci=ci_for(CFG_GH, GH_ROUTES))
    return svc, fake, q, ex, audit, tracker, tmp_path, cfg_dir


def test_spec15_failure_without_screenshot_or_log_is_reported_not_drafted(env):
    svc, *_ = env
    res = svc.sync_ci()
    by_test = {r["test"]: r for r in res["results"]}
    assert by_test["shop.CartTest.test_total"]["status"] == "needs_evidence"
    assert "screenshot" in by_test["shop.CartTest.test_total"]["message"].lower()
    assert by_test["shop.CartTest.test_total"]["drafts"] == []
    assert by_test["shop.LoginTest.test_login"]["status"] == "draft"


def test_spec15_sync_ci_drafts_masked_bugs_and_skips_seen_runs(env):
    svc, fake, q, ex, audit, tracker, tmp, cfg_dir = env
    res = svc.sync_ci()
    assert res["status"] == "done" and res["processed"] == 1 and res["skipped_seen"] == 0
    d = next(d for r in res["results"] for d in r["drafts"])
    assert d["kind"] == "bug" and d["environment"] == "CI staging" and "AI-generated" in d["labels"]
    assert not any(x in p for x in RAW for p in fake.prompts)
    assert not any(x in json.dumps(res) for x in RAW)
    stored = (tmp / "audit.jsonl").read_text(encoding="utf-8") + (tmp / "ci_state.json").read_text(encoding="utf-8")
    assert not any(x in stored for x in RAW) and "tok-ABC123" not in stored
    assert q.all() == [] and tracker.issues == []
    again = svc.sync_ci()
    assert again["skipped_seen"] == 1 and again["processed"] == 0 and again["results"] == []


def test_spec15_sync_ci_stops_at_budget(tmp_path, write_cfg, cfg_dir, audit):
    write_cfg(max_calls=1)
    write_drop(tmp_path / "drop", runs=("run1", "run2"))
    cfg = {"enabled": True, "provider": "folder", "folder": {"path": str(tmp_path / "drop")}, "lookback_days": 30,
           "max_runs": 10}
    svc, *_ = build_service(tmp_path, cfg_dir, audit, FakeTracker(), ci=CISetup(cfg, env={}, clock=lambda: NOW))
    res = svc.sync_ci()
    assert res["paused"] is True and res["status"] == "paused" and res["processed"] == 1
    state = json.loads((tmp_path / "ci_state.json").read_text(encoding="utf-8"))["seen"]
    assert len(state) == 1 and set(state) <= {"folder-run1", "folder-run2"}  # newest first; the paused run is not marked seen


def test_spec15_same_failing_test_across_runs_gives_one_dedupe_key(tmp_path, write_cfg, cfg_dir, audit):
    write_cfg()
    write_drop(tmp_path / "drop", runs=("run1", "run2"))
    cfg = {"enabled": True, "provider": "folder", "folder": {"path": str(tmp_path / "drop")}, "lookback_days": 30,
           "max_runs": 10}
    svc, *_ = build_service(tmp_path, cfg_dir, audit, FakeTracker(), ci=CISetup(cfg, env={}, clock=lambda: NOW))
    keys = {d["dedupe_key"] for r in svc.sync_ci()["results"] for d in r["drafts"]}
    assert len(keys) == 1


# ---- evidence attachment -------------------------------------------------------------------------
def approved(env):
    svc, fake, q, ex, audit, tracker, tmp, cfg_dir = env
    d = next(d for r in svc.sync_ci()["results"] for d in r["drafts"])
    item = svc.submit_draft(d["draft_id"])
    return svc, item, d


def set_evidence(cfg_dir, on):
    p = cfg_dir / "demo.yaml"
    cfg = yaml.safe_load(p.read_text(encoding="utf-8"))
    cfg["evidence"] = {"attach_screenshots": on}
    p.write_text(yaml.safe_dump(cfg), encoding="utf-8")


def test_spec15_approved_bug_attaches_masked_log_and_links_in_comment(env):
    svc, fake, q, ex, audit, tracker, tmp, cfg_dir = env
    svc2, item, d = approved(env)
    res = svc2.approve(item)
    assert res["status"] == "created" and len(tracker.issues) == 1
    (folder, files), = tracker.evidence.items()
    assert [n for n, _ in files if n.endswith(".log")] and not [n for n, _ in files if n.endswith(".png")]
    for _, data in files:
        assert not any(x.encode() in data for x in RAW)  # the stored log is the masked one
    assert any("fake://evidence/" in body for _, body in tracker.comments)
    assert res["evidence"] and all(u.startswith("fake://evidence/") for u in res["evidence"])
    e = [x for x in read_audit(audit) if x.get("action") == "evidence_attached"][-1]
    assert e["files"] and e["urls"] and "content" not in e
    assert "Evidence: " in tracker.issues[0]["body"] and str(tmp) not in tracker.issues[0]["body"]  # no local paths


def test_spec15_screenshots_are_not_uploaded_unless_enabled(env):
    svc, fake, q, ex, audit, tracker, tmp, cfg_dir = env
    svc2, item, d = approved(env)
    svc2.approve(item)
    names = [n for fs in tracker.evidence.values() for n, _ in fs]
    assert not any(n.endswith(".png") for n in names)
    assert any(x.get("action") == "evidence_skipped" and "screenshot" in x["reason"] for x in read_audit(audit))


def test_spec15_screenshots_uploaded_when_enabled_and_audited(env):
    svc, fake, q, ex, audit, tracker, tmp, cfg_dir = env
    set_evidence(cfg_dir, True)
    svc2, item, d = approved(env)
    svc2.approve(item)
    names = [n for fs in tracker.evidence.values() for n, _ in fs]
    assert any(n.endswith(".png") for n in names)
    assert [x for x in read_audit(audit) if x.get("action") == "evidence_attached"][-1]["screenshots_attested"] is True


def test_spec15_evidence_failure_keeps_the_issue_and_is_audited(env):
    svc, fake, q, ex, audit, tracker, tmp, cfg_dir = env
    tracker.fail_store = True
    svc2, item, d = approved(env)
    res = svc2.approve(item)
    assert res["status"] == "created" and len(tracker.issues) == 1 and res["evidence"] == []
    assert any(x.get("action") == "evidence_failed" for x in read_audit(audit))
    assert tracker.comments == []


def test_spec15_duplicate_create_uploads_no_evidence(env):
    svc, fake, q, ex, audit, tracker, tmp, cfg_dir = env
    svc2, item, d = approved(env)
    svc2.approve(item)
    again = svc2.approve(item)
    assert again["status"] == "duplicate" and len(tracker.issues) == 1 and len(tracker.evidence) == 1


def test_spec15_evidence_paths_outside_evidence_dir_are_refused(tmp_path, write_cfg, cfg_dir, audit):
    write_cfg()
    ev = tmp_path / "ev"
    ev.mkdir()
    inside = ev / "R-9.log"
    inside.write_text("masked log", encoding="utf-8")
    outside = tmp_path / "secret.txt"
    outside.write_text("do not upload me", encoding="utf-8")
    tracker = FakeTracker()
    ex = Executor(tracker, audit, cfg_dir, evidence_dir=ev)
    d = make_draft(kind="bug")
    d.update(actual="x", severity="major", environment="CI", evidence=[str(outside), str(inside)], dedupe_key="k-ev")
    ex.approve(d, approver="owner", project="demo")
    uploaded = [n for fs in tracker.evidence.values() for n, _ in fs]
    assert uploaded == ["R-9.log"]
    assert any(x.get("action") == "evidence_refused" for x in read_audit(audit))
    no_dir = Executor(FakeTracker(), audit, cfg_dir)  # no evidence dir configured: refuse everything
    t2 = no_dir._tracker
    d2 = {**d, "dedupe_key": "k-ev2"}
    no_dir.approve(d2, approver="owner", project="demo")
    assert t2.evidence == {}


def test_spec15_only_executor_uploads_evidence():
    callers = [p.name for p in (ROOT / "src").rglob("*.py") if ".store_evidence(" in p.read_text(encoding="utf-8")]
    assert callers == ["executor.py"]


class FakeGitHub:
    def __init__(self):
        self.calls = []

    def _r(self, status, body=None):
        class R:
            status_code = status

            def json(self_):
                return body or {}
        return R()

    def get(self, url, headers=None, timeout=None, params=None):
        self.calls.append(("GET", url, None))
        if url.endswith("/branches/sentinel-evidence"):
            return self._r(404)
        if url.endswith("/repos/o/r"):
            return self._r(200, {"default_branch": "main"})
        if url.endswith("/git/ref/heads/main"):
            return self._r(200, {"object": {"sha": "abc123"}})
        return self._r(404)

    def post(self, url, headers=None, json=None, timeout=None):
        self.calls.append(("POST", url, json))
        return self._r(201, {"ref": "x"})

    def put(self, url, headers=None, json=None, timeout=None):
        self.calls.append(("PUT", url, json))
        return self._r(201, {"content": {"sha": "s"}})


def test_spec15_github_tracker_stores_evidence_on_an_evidence_branch():
    import base64
    s = FakeGitHub()
    t = GitHubIssuesTracker(repo="o/r", token="t", session=s, own_repo=None)
    urls = t.store_evidence("abc123def456", [("R-1.log", b"masked log"), ("bad name?.png", PNG)])
    assert urls == ["https://github.com/o/r/blob/sentinel-evidence/evidence/abc123def456/R-1.log",
                    "https://github.com/o/r/blob/sentinel-evidence/evidence/abc123def456/bad_name_.png"]
    assert ("POST", "https://api.github.com/repos/o/r/git/refs", {"ref": "refs/heads/sentinel-evidence", "sha": "abc123"}) in s.calls
    puts = [c for c in s.calls if c[0] == "PUT"]
    assert len(puts) == 2 and puts[0][2]["branch"] == "sentinel-evidence"
    assert base64.b64decode(puts[0][2]["content"]) == b"masked log"
    assert all("/issues" not in c[1] for c in s.calls)  # evidence never touches the issue list


def test_spec15_ci_status_and_check_report_plainly_without_tokens():
    s = ci_for(CFG_GH, GH_ROUTES)
    st = s.status()
    assert st["enabled"] and st["provider"] == "github_actions" and st["token_set"] is True
    assert "tok-ABC123" not in json.dumps(st)
    bare = CISetup(CFG_GH, env={}, session=FakeHTTP({}), clock=lambda: NOW).status()
    assert bare["token_set"] is False and any("SENTINEL_CI_TOKEN" in p for p in bare["problems"])
    out = []
    results = run_check(s, out=out.append)
    text = "\n".join(out)
    assert "gh-101" in text and "2 failed" in text and "1 with a screenshot" in text
    assert "tok-ABC123" not in text and "step failed" not in text  # ids and counts only, never log text
    assert results and results[0][1] is True
