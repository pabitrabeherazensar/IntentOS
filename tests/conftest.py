import json
from pathlib import Path

import pytest
import yaml

from sentinel.guardrails.audit import AuditLog
from sentinel.trackers.fake import FakeTracker

ROOT = Path(__file__).resolve().parent.parent


def make_draft(status="approved", approver="owner", at="2026-11-30T10:00:00Z", kind="story"):
    return {
        "schema_version": "1.0", "draft_id": "D-0001", "kind": kind,
        "title": "Single sign-on", "given": ["a user"], "when": ["they log in"],
        "then": ["they are signed in"], "source_refs": ["thread-1"], "spec_ref": None,
        "labels": ["AI-generated"], "dedupe_key": "k-1",
        "approval": {"status": status, "approver": approver, "at": at},
    }


@pytest.fixture
def cfg_dir(tmp_path):
    d = tmp_path / "projects"
    d.mkdir()
    return d


@pytest.fixture
def write_cfg(cfg_dir):
    def _w(kill_switch=False, max_calls=50, max_tokens=100000):
        (cfg_dir / "demo.yaml").write_text(yaml.safe_dump({
            "project": "demo", "kill_switch": kill_switch,
            "budget": {"max_calls": max_calls, "max_tokens": max_tokens},
            "thresholds": {"confidence": 0.70, "approval_expiry_days": 7},
            "max_revision_rounds": 2}), encoding="utf-8")
    return _w


@pytest.fixture
def audit(tmp_path):
    return AuditLog(tmp_path / "audit.jsonl")


@pytest.fixture
def tracker():
    return FakeTracker()


def read_audit(audit):
    p = audit.path
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
