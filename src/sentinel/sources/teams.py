"""Opted-in Teams channels as read-only threads (DAT-3, DAT-6). Root message plus replies per thread.

Author names are never read into the text (RAI-1, DAT-8). System and deleted messages are skipped.
Known limit to verify on a real tenant: a thread is picked up when its root or a reply is inside the lookback
window, and replies are only fetched for roots whose own timestamp is inside it.
"""
from datetime import datetime

from sentinel.sources.textutil import html_to_text, tidy


def _ts(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def _live(m: dict) -> bool:
    return m.get("messageType") == "message" and not m.get("deletedDateTime")


def _text(m: dict) -> str:
    body = m.get("body") or {}
    content = body.get("content") or ""
    text = html_to_text(content) if body.get("contentType") == "html" else tidy(content)
    return f"{m['subject']}. {text}".strip() if m.get("subject") and text else text


class TeamsChannelSource:
    def __init__(self, client, channels: list[dict], since: datetime):
        self.client, self.channels, self.since = client, channels, since

    def threads(self):
        for ch in self.channels:
            team, chan = ch["team_id"], ch["channel_id"]
            base = f"/teams/{team}/channels/{chan}/messages"
            for root in self.client.pages(base, {"$top": "50"}, max_pages=5):
                if not _live(root):
                    continue
                created, modified = _ts(root.get("createdDateTime")), _ts(root.get("lastModifiedDateTime"))
                if max(t for t in (created, modified) if t) < self.since:
                    continue
                replies = [m for m in self.client.pages(f"{base}/{root['id']}/replies", {"$top": "50"}, max_pages=5)
                           if _live(m)]
                msgs = sorted([root, *replies], key=lambda m: m.get("createdDateTime") or "")
                text = "\n".join(t for t in (_text(m) for m in msgs) if t)
                if not text.strip():
                    continue
                yield {"source": "teams", "thread_id": f"teams:{chan}:{root['id']}", "last_id": msgs[-1]["id"],
                       "link": root.get("webUrl") or f"teams://{team}/{chan}/{root['id']}", "text": text}
