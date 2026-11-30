import json
from collections import Counter

import jsonschema

from conftest import ROOT

D = ROOT / "data" / "synthetic"


def load(name):
    return json.loads((D / name).read_text(encoding="utf-8"))


def test_sizes_match_one_day_build():
    assert len(load("sow.json")["clauses"]) == 15
    assert len(load("backlog.json")["stories"]) == 20
    assert len(load("sprints.json")["sprints"]) == 6
    labels = load("labels.json")["labels"]
    assert len(labels) == 30
    assert Counter(x["label"] for x in labels) == {"in_scope": 10, "clarification": 10, "new_scope": 10}
    assert sum(x["split"] == "heldout" for x in labels) == 10


def test_backlog_and_labels_point_at_real_clauses():
    ids = {c["id"] for c in load("sow.json")["clauses"]}
    assert all(s["clause"] in ids for s in load("backlog.json")["stories"])
    assert all(x["clause"] in ids for x in load("labels.json")["labels"] if x["clause"])


def test_runs_validate_and_have_evidence_files():
    schema = json.loads((ROOT / "schemas" / "run-result.v1.json").read_text(encoding="utf-8"))
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((D / "runs").glob("R-*.json"))]
    assert Counter(r["status"] for r in runs) == {"failed": 8, "passed": 4}
    for r in runs:
        jsonschema.validate(r, schema)
        if r["status"] == "failed":
            assert (ROOT / r["screenshot"]).exists() and (ROOT / r["log"]).exists()
