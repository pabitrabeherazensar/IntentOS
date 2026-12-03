"""Read-only CI client (DAT-6). There is deliberately no post, put, patch or delete method.

Only URLs under the configured base are called. Throttling is retried. Failures become plain messages and
response bodies are never copied into them. Downloads are size-capped.
"""
import time

import requests

import sentinel.net  # noqa: F401  (OS certificate store for corporate TLS)

MAX_RETRIES = 3
MAX_BYTES = 25_000_000


class CIError(Exception):
    pass


class CIClient:
    def __init__(self, base, headers, session=None, sleep=time.sleep, max_bytes=MAX_BYTES):
        self._base, self._headers = base.rstrip("/"), dict(headers)
        self._s, self._sleep, self._max = session or requests, sleep, max_bytes

    def __repr__(self):
        return f"CIClient(base={self._base!r})"  # never shows the headers, which hold the token

    def _request(self, path, params=None, stream=False):
        url = path if path.startswith("http") else self._base + path
        if not url.startswith(self._base):
            raise CIError("Refusing to call a URL outside the configured CI system.")
        for attempt in range(MAX_RETRIES + 1):
            r = self._s.get(url, params=params, headers=self._headers, timeout=60, stream=stream)
            if r.status_code in (429, 503) and attempt < MAX_RETRIES:
                try:
                    wait = int(r.headers.get("Retry-After", 1))
                except (TypeError, ValueError):
                    wait = 1
                self._sleep(min(max(wait, 1), 60))
                continue
            break
        if r.status_code == 200:
            return r
        if r.status_code in (401, 403):
            raise CIError(f"The CI system rejected the token ({r.status_code}). Check that SENTINEL_CI_TOKEN is "
                          "valid and has read access.")
        if r.status_code == 404:
            raise CIError("Not found on the CI system. Check the repo, workflow, pipeline or job names in the config.")
        raise CIError(f"The CI system returned {r.status_code}.")

    def json(self, path, params=None) -> dict:
        return self._request(path, params).json()

    def bytes(self, path, params=None) -> bytes:
        r = self._request(path, params, stream=True)
        chunks = r.iter_content(65536) if hasattr(r, "iter_content") else [r.content]
        data, n = [], 0
        for c in chunks:
            n += len(c)
            if n > self._max:
                raise CIError("A CI download is too large.")
            data.append(c)
        return b"".join(data)

    def text(self, path, params=None) -> str:
        return self.bytes(path, params).decode("utf-8", "replace")
