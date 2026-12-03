"""One shared project mailbox folder as read-only threads grouped by conversation (DAT-3, DAT-6).

Senders and recipients are never read. Quoted history is trimmed so each reply is read once.
"""
from datetime import datetime

from sentinel.sources.textutil import html_to_text, trim_quoted

FIELDS = "id,conversationId,subject,body,receivedDateTime,webLink"


def _body(m: dict) -> str:
    b = m.get("body") or {}
    raw = b.get("content") or ""
    return trim_quoted(html_to_text(raw) if b.get("contentType") == "html" else raw)


class OutlookMailSource:
    def __init__(self, client, mailbox: str, folder: str, since: datetime):
        self.client, self.mailbox, self.folder, self.since = client, mailbox, folder, since

    def threads(self):
        params = {"$filter": f"receivedDateTime ge {self.since.strftime('%Y-%m-%dT%H:%M:%SZ')}",
                  "$select": FIELDS, "$orderby": "receivedDateTime desc", "$top": "25"}
        rows = self.client.pages(f"/users/{self.mailbox}/mailFolders/{self.folder}/messages", params,
                                 {"Prefer": 'outlook.body-content-type="text"'}, max_pages=4)
        by_conv: dict[str, list[dict]] = {}
        for m in rows:
            if m.get("conversationId"):
                by_conv.setdefault(m["conversationId"], []).append(m)
        for cid, msgs in by_conv.items():
            msgs.sort(key=lambda m: m.get("receivedDateTime") or "")
            parts = [p for p in (_body(m) for m in msgs) if p]
            if not parts:
                continue
            subject = (msgs[0].get("subject") or "").strip()
            text = "\n\n".join(([subject] if subject else []) + parts)
            yield {"source": "outlook", "thread_id": f"mail:{cid}", "last_id": msgs[-1]["id"],
                   "link": msgs[0].get("webLink") or f"mailto-thread:{cid}", "text": text}
