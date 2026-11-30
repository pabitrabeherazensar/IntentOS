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


def paths():
    load_dotenv(ROOT / ".env")
    return (Path(os.environ.get("SENTINEL_QUEUE", ROOT / "audit" / "queue.json")),
            Path(os.environ.get("SENTINEL_AUDIT", ROOT / "audit" / "audit.jsonl")))


def make_tracker(project="demo"):
    """Fake tracker unless SENTINEL_TRACKER=github and the sandbox repo is configured."""
    if os.environ.get("SENTINEL_TRACKER", "github" if os.environ.get("SANDBOX_TRACKER_WRITE_TOKEN") else "fake") == "fake":
        return FakeTracker()
    from sentinel.trackers.github_issues import GitHubIssuesTracker
    return GitHubIssuesTracker(repo=load_project(project)["tracker"]["sandbox_repo"])


def make_owner(project="demo"):
    qpath, apath = paths()
    audit = AuditLog(apath)
    queue = Queue(qpath)
    return Owner(queue, Executor(make_tracker(project), audit), project), queue, audit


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
        real = GitHubModelsLLM(model=load_project(project).get("llm", {}).get("model", "openai/gpt-4o-mini"))
    llm = build_llm(real, project, f"chat-{session}", audit)
    data = ROOT / "data" / "synthetic"
    pipe = Pipeline(llm, project, audit, queue, data, evidence_dir=ROOT / "audit" / "evidence")
    return Assistant(pipe, queue, audit, project, evidence_dir=ROOT / "audit" / "evidence", session=session), \
        queue, audit, offline
