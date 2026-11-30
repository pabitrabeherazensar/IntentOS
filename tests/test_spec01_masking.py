import json

import pytest

from conftest import ROOT
from sentinel.guardrails.masking import mask
from sentinel.llm.fake import FakeLLM
from sentinel.llm.masked import MaskedLLM
from sentinel.sources.simulated import SimulatedFeed, ingest

THREADS = ROOT / "data" / "synthetic" / "threads.json"
RAW = ["Priya Natarajan", "Tom Becker", "Aisha Khan", "Marcus Lindqvist", "Elena Rossi",
       "@example.com", "Northwind"]


def test_spec01_masks_name_and_email_in_stored_text(tmp_path):
    msg = "Please ask Priya Natarajan (priya.natarajan@example.com) at Northwind Traders."
    out = mask(msg)
    assert "Priya" not in out and "@example.com" not in out and "Northwind" not in out
    assert "<PERSON>" in out and "<EMAIL>" in out and "<CLIENT>" in out
    store = tmp_path / "masked.jsonl"
    ingest(SimulatedFeed(THREADS), store)
    text = store.read_text(encoding="utf-8")
    assert not any(r in text for r in RAW)


def test_spec01_model_input_contains_no_raw_pii():
    fake = FakeLLM(replies=["ok"])
    MaskedLLM(fake).complete("Classify: Tom Becker (tom.becker@example.com) wants SSO for Northwind Traders")
    assert len(fake.prompts) == 1
    assert not any(r in fake.prompts[0] for r in RAW)
    assert "SSO" in fake.prompts[0]


def test_spec01_stores_masked_text_and_source_ref_only(tmp_path):
    store = tmp_path / "masked.jsonl"
    n = ingest(SimulatedFeed(THREADS), store)
    rows = [json.loads(line) for line in store.read_text(encoding="utf-8").splitlines()]
    assert n == len(rows) == 60
    for r in rows:
        assert set(r) == {"id", "thread_id", "masked_text", "source_ref"}
        assert r["source_ref"].startswith("sim://")
