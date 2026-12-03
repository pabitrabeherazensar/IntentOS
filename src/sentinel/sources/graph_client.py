"""Read-only Microsoft Graph client (DAT-6). There is deliberately no post, put, patch or delete method.

Follows paging, retries throttling (429, 503) with Retry-After, and turns failures into plain messages.
Response bodies are never copied into error text, because they can hold user content.
"""
import time

import requests

import sentinel.net  # noqa: F401  (OS certificate store for corporate TLS)
from sentinel.sources.graph_auth import NOT_SIGNED_IN, AuthRequired

BASE = "https://graph.microsoft.com/v1.0"
MAX_RETRIES = 3


class GraphError(Exception):
    pass


def _code(r) -> str:
    try:
        return str(r.json()["error"]["code"])
    except Exception:
        return "unknown"


class GraphClient:
    def __init__(self, token_provider, session=None, sleep=time.sleep, base=BASE):
        self._token, self._s, self._sleep, self._base = token_provider, session or requests, sleep, base

    def get(self, path, params=None, headers=None) -> dict:
        url = path if path.startswith("http") else self._base + path
        if not url.startswith(self._base):
            raise GraphError("Refusing to call a URL outside Microsoft Graph.")
        h = {"Authorization": f"Bearer {self._token()}", **(headers or {})}
        for attempt in range(MAX_RETRIES + 1):
            r = self._s.get(url, params=params, headers=h, timeout=30)
            if r.status_code in (429, 503) and attempt < MAX_RETRIES:
                try:
                    wait = int(r.headers.get("Retry-After", 1))
                except (TypeError, ValueError):
                    wait = 1
                self._sleep(min(max(wait, 1), 60))
                continue
            break
        if r.status_code == 200:
            return r.json()
        code = _code(r)
        if r.status_code == 401:
            raise AuthRequired(NOT_SIGNED_IN)
        if r.status_code == 403:
            raise GraphError(f"Access denied ({code}). Check that admin consent was granted for the Graph "
                             "permissions and that the signed-in user is a member of the team or has access "
                             "to the mailbox.")
        if r.status_code == 404:
            raise GraphError(f"Not found ({code}). Check the team, channel, mailbox and folder IDs in the config.")
        raise GraphError(f"Microsoft Graph returned {r.status_code} ({code}).")

    def pages(self, path, params=None, headers=None, max_pages=20):
        data, n = self.get(path, params, headers), 1
        while True:
            yield from data.get("value", [])
            nxt = data.get("@odata.nextLink")
            if not nxt or n >= max_pages:
                return
            data, n = self.get(nxt, None, headers), n + 1
