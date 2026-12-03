from typing import Protocol


class Tracker(Protocol):
    def create_issue(self, issue: dict) -> str:
        """issue: {title, body, labels, dedupe_key}. Returns the issue id or URL."""

    def add_comment(self, issue_id: str, body: str) -> None: ...

    def find_by_dedupe_key(self, key: str) -> str | None:
        """Id or URL of an existing issue carrying the hidden dedupe marker, or None."""

    def store_evidence(self, folder: str, files: list[tuple[str, bytes]]) -> list[str]:
        """Store evidence files (name, bytes) and return a link for each, in order. Called only by the executor."""
