"""Owner approval queue: a small JSON file (not the audit log). Items wait here for the card."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


class Queue:
    def __init__(self, path):
        self.path = Path(path)

    def _load(self) -> list[dict]:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []

    def _save(self, items):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")

    def add(self, item: dict) -> None:
        items = self._load()
        item.setdefault("status", "pending")
        item.setdefault("created_at", datetime.now(timezone.utc).isoformat())
        items.append(item)
        self._save(items)

    def get(self, item_id: str) -> dict:
        return next(i for i in self._load() if i["item_id"] == item_id)

    def all(self) -> list[dict]:
        return self._load()

    def pending(self, expiry_days: int = 7) -> list[dict]:
        cutoff = datetime.now(timezone.utc) - timedelta(days=expiry_days)
        return [i for i in self._load() if i["status"] == "pending"
                and datetime.fromisoformat(i["created_at"]) >= cutoff]

    def mark(self, item_id: str, status: str, result: str | None = None) -> None:
        items = self._load()
        for i in items:
            if i["item_id"] == item_id:
                i["status"], i["result"] = status, result
        self._save(items)
