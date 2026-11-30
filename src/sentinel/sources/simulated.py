"""Simulated chat feed from a JSON file (EXC-4), plus ingest: mask and store (DAT-8)."""
import json
from pathlib import Path
from typing import Iterator

from sentinel.guardrails.masking import mask


class SimulatedFeed:
    def __init__(self, path):
        self.path = Path(path)

    def messages(self) -> Iterator[dict]:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        for t in data["threads"]:
            for m in t["messages"]:
                yield {"id": m["id"], "thread_id": t["thread_id"], "author": m["author"],
                       "text": m["text"], "link": m["link"]}


def ingest(source, store_path) -> int:
    """Store masked text and the source link only. The raw message and author are dropped."""
    store_path = Path(store_path)
    store_path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with store_path.open("w", encoding="utf-8") as f:
        for m in source.messages():
            row = {"id": m["id"], "thread_id": m["thread_id"],
                   "masked_text": mask(m["text"]), "source_ref": m["link"]}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    return n
