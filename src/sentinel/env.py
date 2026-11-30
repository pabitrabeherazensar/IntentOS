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
