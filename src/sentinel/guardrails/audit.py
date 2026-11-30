"""Append-only JSONL audit log (AUD-1, AUD-2, AUD-3). No edit or delete API."""
import json
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_PATH = Path("audit") / "audit.jsonl"


class AuditLog:
    def __init__(self, path: Path | str = DEFAULT_PATH, prompt_version: str = "none",
                 model: str = "none", schema_version: str = "1.0"):
        self.path = Path(path)
        self._meta = {"schema_version": schema_version, "prompt_version": prompt_version,
                      "model": model}

    def append(self, **fields) -> dict:
        entry = {"ts": datetime.now(timezone.utc).isoformat(), **self._meta, **fields}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry
