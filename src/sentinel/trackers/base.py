from typing import Protocol


class Tracker(Protocol):
    def create_issue(self, issue: dict) -> str:
        """issue: {title, body, labels, dedupe_key}. Returns the issue id or URL."""

    def add_comment(self, issue_id: str, body: str) -> None: ...

    def find_by_dedupe_key(self, key: str) -> str | None:
        """Id or URL of an existing issue carrying the hidden dedupe marker, or None."""
