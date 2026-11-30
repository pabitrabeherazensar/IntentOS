from sentinel.trackers.render import marker


class FakeTracker:
    def __init__(self):
        self.issues: list[dict] = []
        self.comments: list[tuple[str, str]] = []

    def create_issue(self, issue: dict) -> str:
        self.issues.append(issue)
        return f"ISSUE-{len(self.issues)}"

    def add_comment(self, issue_id: str, body: str) -> None:
        self.comments.append((issue_id, body))

    def find_by_dedupe_key(self, key: str) -> str | None:
        for i, d in enumerate(self.issues, 1):
            if marker(key) in d["body"]:
                return f"ISSUE-{i}"
        return None
