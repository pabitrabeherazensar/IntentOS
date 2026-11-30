"""Strict schema validation for every agent input and output (AGT-1, AGT-4). Never repairs."""
import json
from functools import lru_cache
from pathlib import Path

import jsonschema

SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"


class SchemaError(ValueError):
    pass


@lru_cache(maxsize=None)
def _validator(name: str):
    schema = json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))
    return jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())


def validate(obj, schema_name: str) -> None:
    errors = sorted(_validator(schema_name).iter_errors(obj), key=lambda e: list(e.path))
    if errors:
        raise SchemaError("; ".join(e.message for e in errors[:3]))
