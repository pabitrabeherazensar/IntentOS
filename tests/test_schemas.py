import json

import jsonschema
import pytest

from conftest import ROOT, make_draft

SCHEMAS = sorted((ROOT / "schemas").glob("*.json"))


@pytest.mark.parametrize("path", SCHEMAS, ids=lambda p: p.name)
def test_schema_is_valid_2020_12(path):
    jsonschema.Draft202012Validator.check_schema(json.loads(path.read_text(encoding="utf-8")))


def test_draft_schema_accepts_valid_and_rejects_unknown_fields():
    s = json.loads((ROOT / "schemas" / "draft.v1.json").read_text(encoding="utf-8"))
    v = jsonschema.Draft202012Validator(s)
    v.validate(make_draft())
    bad = make_draft()
    bad["surprise"] = 1
    with pytest.raises(jsonschema.ValidationError):
        v.validate(bad)
