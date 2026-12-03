"""A fake Microsoft Graph for tests. It answers GET only; any other call fails the test (DAT-6).

Response shapes follow the Graph documentation. They are not verified against a real tenant.
"""
BASE = "https://graph.microsoft.com/v1.0"
STORY = ("We agreed to support saved cards at checkout so customers do not retype details. "
         "Contact Priya Natarajan (priya.natarajan@example.com).")


class FakeResponse:
    def __init__(self, body, status=200, headers=None):
        self._body, self.status_code, self.headers = body, status, headers or {}
        self.text = str(body)

    def json(self):
        return self._body


class FakeGraph:
    """routes: path (query ignored unless the full path+query is listed) -> body, (status, body, headers), or a list of those."""

    def __init__(self, routes):
        self.routes = {k: (list(v) if isinstance(v, list) else v) for k, v in routes.items()}
        self.calls: list[str] = []

    def get(self, url, params=None, headers=None, timeout=None):
        path = url[len(BASE):] if url.startswith(BASE) else url
        self.calls.append(path)
        key = path if path in self.routes else path.split("?")[0]
        if key not in self.routes:
            return FakeResponse({"error": {"code": "NotFound", "message": "no such route"}}, 404)
        val = self.routes[key]
        if isinstance(val, list):
            val = val.pop(0) if len(val) > 1 else val[0]
        if isinstance(val, tuple):  # (status, body, headers)
            status, body, hdrs = val
            return FakeResponse(body, status, hdrs)
        return FakeResponse(val)

    def _no(self, *a, **k):
        raise AssertionError("a non-GET Graph call was attempted (ingestion is read-only, DAT-6)")

    post = put = patch = delete = _no


def msg(mid, created, content, kind="message", html=True, deleted=None, web=None, author="Priya Natarajan"):
    return {"id": mid, "messageType": kind, "createdDateTime": created, "lastModifiedDateTime": created,
            "deletedDateTime": deleted, "subject": None,
            "from": {"user": {"displayName": author}},
            "body": {"contentType": "html" if html else "text", "content": content},
            "webUrl": web or f"https://teams.microsoft.com/l/message/C1/{mid}"}


TEAMS_ROUTES = {
    "/teams/T1/channels/C1/messages": {"value": [
        msg("m1", "2026-12-01T09:00:00.000Z",
            '<p>We agreed to support saved cards at checkout so customers do not retype details. '
            'Contact <at id="0">Priya Natarajan</at> (priya.natarajan@example.com)</p>'),
        msg("m2", "2026-12-01T09:05:00.000Z", "<systemEventMessageMention/>", kind="systemEventMessage"),
        msg("m3", "2026-12-01T09:10:00.000Z", "", deleted="2026-12-01T09:11:00Z"),
        msg("m0", "2026-10-01T09:00:00.000Z", "<p>old thread from long ago</p>"),
    ]},
    "/teams/T1/channels/C1/messages/m1/replies": {"value": [
        msg("r1", "2026-12-01T10:00:00.000Z",
            "Yes please. Tom Becker will confirm the scope with Northwind Traders.", html=False,
            author="Elena Rossi"),
        msg("r2", "2026-12-01T10:05:00.000Z", "oops", deleted="2026-12-01T10:06:00Z"),
    ]},
    "/me": {"userPrincipalName": "anna@example.com", "mail": "anna@example.com", "displayName": "Anna"},
}

MAIL_BODY_1 = ("Hi team, we should support saved cards at checkout so customers do not retype details.\n"
               "Regards,\nPriya Natarajan priya.natarajan@example.com\n\n"
               "From: Tom Becker\nSent: Monday\nSubject: old\nQUOTED-OLD-TEXT")
MAIL_BODY_2 = "Agreed.\n\nOn Mon, Dec 1, 2026 at 9:00 AM Priya <p@x.com> wrote:\n> QUOTED-REPLY-TEXT"

MAIL_ROUTES = {
    "/users/project-inbox@example.com/mailFolders/Inbox/messages": {"value": [
        {"id": "e1", "conversationId": "AAQk1", "subject": "Saved cards", "receivedDateTime": "2026-12-01T08:00:00Z",
         "body": {"contentType": "text", "content": MAIL_BODY_1}, "webLink": "https://outlook.office.com/mail/e1"},
        {"id": "e2", "conversationId": "AAQk1", "subject": "RE: Saved cards", "receivedDateTime": "2026-12-01T09:30:00Z",
         "body": {"contentType": "text", "content": MAIL_BODY_2}, "webLink": "https://outlook.office.com/mail/e2"},
        {"id": "e3", "conversationId": "AAQk2", "subject": "Lunch menu", "receivedDateTime": "2026-12-01T11:00:00Z",
         "body": {"contentType": "text", "content": "Pizza on Friday"}, "webLink": "https://outlook.office.com/mail/e3"},
    ]},
}

CHECK_ROUTES = {
    "/me/joinedTeams": {"value": [{"id": "T1", "displayName": "Project Alpha"}]},
    "/teams/T1/channels": {"value": [{"id": "C1", "displayName": "General"}]},
}

CFG = {"enabled": True, "tenant_id": "tenant-123", "client_id": "client-456",
       "teams": [{"team_id": "T1", "channel_id": "C1", "name": "General"}],
       "mail": {"mailbox": "project-inbox@example.com", "folder": "Inbox"},
       "lookback_days": 7, "max_threads": 10}
