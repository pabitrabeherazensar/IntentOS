"""Build the real wiring from environment and config. Secrets only from the environment (DAT-7)."""
import os
from pathlib import Path

from dotenv import load_dotenv

from sentinel.config import load_project
from sentinel.executor import Executor
from sentinel.guardrails.audit import AuditLog
from sentinel.owner import Owner
from sentinel.queue import Queue
from sentinel.trackers.fake import FakeTracker

ROOT = Path(__file__).resolve().parents[2]


def home() -> Path | None:
    """The project's `.sentinel` folder when running as a plugin (SPEC-13). None means the repo layout."""
    h = os.environ.get("SENTINEL_HOME")
    return Path(h) if h else None


def data_dir() -> Path:
    h = home()
    return h / "baseline" if h else ROOT / "data" / "synthetic"


def config_dir() -> Path | None:
    h = home()
    return h / "config" if h else None


def paths():
    load_dotenv(ROOT / ".env")
    h = home()
    base = h / "audit" if h else ROOT / "audit"
    return (Path(os.environ.get("SENTINEL_QUEUE", base / "queue.json")),
            Path(os.environ.get("SENTINEL_AUDIT", base / "audit.jsonl")))


def make_tracker(project="demo"):
    """Fake tracker unless SENTINEL_TRACKER=github and the sandbox repo is configured."""
    if os.environ.get("SENTINEL_TRACKER", "github" if os.environ.get("SANDBOX_TRACKER_WRITE_TOKEN") else "fake") == "fake":
        return FakeTracker()
    from sentinel.trackers.github_issues import GitHubIssuesTracker
    return GitHubIssuesTracker(repo=load_project(project, config_dir())["tracker"]["sandbox_repo"])


def make_owner(project="demo"):
    qpath, apath = paths()
    audit = AuditLog(apath)
    queue = Queue(qpath)
    return Owner(queue, Executor(make_tracker(project), audit, config_dir(), evidence_dir=qpath.parent / "evidence"),
                 project), queue, audit


def make_assistant(project="demo", session=None):
    """Assistant for the chat page. Returns (assistant, queue, audit, offline_model: bool)."""
    import uuid

    from sentinel.assistant import Assistant
    from sentinel.llm.fake import FakeLLM
    from sentinel.llm.scripted import scripted_model
    from sentinel.runtime import Pipeline, build_llm

    qpath, apath = paths()
    audit, queue = AuditLog(apath), Queue(qpath)
    session = session or uuid.uuid4().hex[:8]
    offline = os.environ.get("SENTINEL_LLM", "scripted") != "github"
    if offline:
        real = FakeLLM(reply_fn=scripted_model)
    else:
        from sentinel.llm.github_models import GitHubModelsLLM
        real = GitHubModelsLLM(model=load_project(project, config_dir()).get("llm", {}).get("model", "openai/gpt-4o-mini"))
    llm = build_llm(real, project, f"chat-{session}", audit, config_dir())
    evidence = qpath.parent / "evidence"
    pipe = Pipeline(llm, project, audit, queue, data_dir(), config_dir(), evidence_dir=evidence)
    return Assistant(pipe, queue, audit, project, evidence_dir=evidence, session=session), \
        queue, audit, offline


def make_sources(project="project"):
    """Teams and Outlook setup from the project config. Sign-in is a separate step (sentinel-graph-login)."""
    from sentinel.sources.config import SourceSetup
    from sentinel.sources.graph_auth import GraphAuth
    from sentinel.sources.graph_client import GraphClient

    cfg = load_project(project, config_dir()).get("sources") or {}
    qpath, _ = paths()
    auth = GraphAuth(cfg.get("tenant_id", ""), cfg.get("client_id", ""), qpath.parent / "msal_cache.bin")
    return SourceSetup(cfg, auth=auth, client=GraphClient(auth.token))


def make_ci(project="project"):
    """CI/CD failed-run reader from the project config. The read token comes from SENTINEL_CI_TOKEN only."""
    from sentinel.ci.config import CISetup

    return CISetup(load_project(project, config_dir()).get("ci") or {})
