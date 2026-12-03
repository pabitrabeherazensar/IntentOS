"""Fake HTTP and fixtures for the CI tests (SPEC-15). GET only: any other call fails the test (DAT-6).

Shapes follow the public GitHub Actions, Azure DevOps and Jenkins API documentation. They are not
verified against real systems.
"""
import io
import zipfile
from datetime import datetime, timezone

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32
NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)

JUNIT = b"""<?xml version="1.0" encoding="UTF-8"?>
<testsuites>
  <testsuite name="checkout" tests="4" failures="1" errors="1" skipped="1" timestamp="2026-12-02T10:00:00">
    <testcase classname="shop.LoginTest" name="test_login" time="1.2">
      <failure message="expected:&lt;200&gt; but was:&lt;500&gt;" type="AssertionError">AssertionError: expected:&lt;200&gt; but was:&lt;500&gt;
  at shop.LoginTest.test_login(LoginTest.java:42)</failure>
      <system-out>Step 1: open the login page
Step 2: enter the user priya.natarajan@example.com
Step 3: press sign in
[[ATTACHMENT|login-failure.png]]</system-out>
    </testcase>
    <testcase classname="shop.SearchTest" name="test_search" time="0.4"/>
    <testcase classname="shop.CartTest" name="test_skipped" time="0.0"><skipped/></testcase>
    <testcase classname="shop.CartTest" name="test_total" time="0.7">
      <error message="NullPointerException at Cart.total" type="NullPointerException">NullPointerException
  at Cart.total(Cart.java:9)</error>
    </testcase>
  </testsuite>
</testsuites>
"""


def make_zip(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


RESULT_ZIP = make_zip({"test-results/TEST-checkout.xml": JUNIT, "test-results/login-failure.png": PNG,
                       "test-results/run.exe": b"MZ-binary", "test-results/notes.log": b"build log line"})


class FakeResponse:
    def __init__(self, body, status=200, headers=None):
        self.status_code, self.headers = status, headers or {}
        if isinstance(body, bytes):
            self.content, self._json = body, None
        elif isinstance(body, str):
            self.content, self._json = body.encode(), None
        else:
            self.content, self._json = b"", body
        self.text = self.content.decode("utf-8", "replace") if self.content else str(body)

    def json(self):
        return self._json

    def iter_content(self, n=65536):
        for i in range(0, len(self.content), n):
            yield self.content[i:i + n]


class FakeHTTP:
    """routes: full URL (with or without query) -> dict | bytes | str | (status, body, headers) | list of those."""

    def __init__(self, routes):
        self.routes = {k: (list(v) if isinstance(v, list) else v) for k, v in routes.items()}
        self.calls: list[str] = []
        self.headers_seen: list[dict] = []

    def get(self, url, params=None, headers=None, timeout=None, stream=False, **kw):
        self.calls.append(url)
        self.headers_seen.append(headers or {})
        key = url if url in self.routes else url.split("?")[0]
        if key not in self.routes:
            return FakeResponse({"message": "Not Found"}, 404)
        val = self.routes[key]
        if isinstance(val, list):
            val = val.pop(0) if len(val) > 1 else val[0]
        if isinstance(val, tuple):
            status, body, hdrs = val
            return FakeResponse(body, status, hdrs)
        return FakeResponse(val)

    def _no(self, *a, **k):
        raise AssertionError("a non-GET CI call was attempted (CI ingestion is read-only, DAT-6)")

    post = put = patch = delete = _no


GH = "https://api.github.com"
GH_ROUTES = {
    f"{GH}/repos/acme/shop-tests/actions/workflows/tests.yml/runs": {"workflow_runs": [
        {"id": 101, "html_url": "https://github.com/acme/shop-tests/actions/runs/101", "head_branch": "main",
         "created_at": "2026-12-02T10:00:00Z", "conclusion": "failure"}]},
    f"{GH}/repos/acme/shop-tests/actions/runs/101/artifacts": {"artifacts": [
        {"id": 9, "name": "test-results", "expired": False,
         "archive_download_url": f"{GH}/repos/acme/shop-tests/actions/artifacts/9/zip"},
        {"id": 8, "name": "other", "expired": False,
         "archive_download_url": f"{GH}/repos/acme/shop-tests/actions/artifacts/8/zip"}]},
    f"{GH}/repos/acme/shop-tests/actions/artifacts/9/zip": RESULT_ZIP,
    f"{GH}/repos/acme/shop-tests/actions/runs/101/logs": make_zip({"1_test.txt": b"2026-12-02 step failed: 500"}),
}

ADO = "https://dev.azure.com/acme/shop/_apis"
ADO_ROUTES = {
    f"{ADO}/build/builds": {"value": [
        {"id": 55, "buildNumber": "20261202.1", "sourceBranch": "refs/heads/main", "startTime": "2026-12-02T10:00:00Z",
         "_links": {"web": {"href": "https://dev.azure.com/acme/shop/_build/results?buildId=55"}}}]},
    f"{ADO}/build/builds/55/artifacts": {"value": [
        {"name": "test-results", "resource": {
            "downloadUrl": f"{ADO}/build/builds/55/artifacts?artifactName=test-results&$format=zip"}}]},
    f"{ADO}/build/builds/55/artifacts?artifactName=test-results&$format=zip": RESULT_ZIP,
    f"{ADO}/build/builds/55/logs": {"value": [{"id": 1}]},
    f"{ADO}/build/builds/55/logs/1": "2026-12-02 step failed: 500",
}

JK = "https://ci.example.com"
_TS = int(datetime(2026, 12, 2, 10, tzinfo=timezone.utc).timestamp() * 1000)
JK_ROUTES = {
    f"{JK}/job/shop-tests/api/json": {"builds": [
        {"number": 7, "url": f"{JK}/job/shop-tests/7/", "result": "UNSTABLE", "timestamp": _TS},
        {"number": 6, "url": f"{JK}/job/shop-tests/6/", "result": "SUCCESS", "timestamp": _TS}]},
    f"{JK}/job/shop-tests/7/api/json": {"artifacts": [
        {"relativePath": "test-results/TEST-checkout.xml", "fileName": "TEST-checkout.xml"},
        {"relativePath": "test-results/login-failure.png", "fileName": "login-failure.png"},
        {"relativePath": "other/x.bin", "fileName": "x.bin"}]},
    f"{JK}/job/shop-tests/7/artifact/test-results/TEST-checkout.xml": JUNIT,
    f"{JK}/job/shop-tests/7/artifact/test-results/login-failure.png": PNG,
    f"{JK}/job/shop-tests/7/consoleText": "console: step failed: 500",
}

CFG_GH = {"enabled": True, "provider": "github_actions", "environment": "CI staging", "lookback_days": 3,
          "max_runs": 10, "github_actions": {"repo": "acme/shop-tests", "workflow": "tests.yml",
                                             "artifact": "test-results"}}
CFG_ADO = {"enabled": True, "provider": "azure_devops", "lookback_days": 3, "max_runs": 10,
           "azure_devops": {"organization": "acme", "project": "shop", "pipeline_id": 12, "artifact": "test-results"}}
CFG_JK = {"enabled": True, "provider": "jenkins", "lookback_days": 3, "max_runs": 10,
          "jenkins": {"url": JK, "job": "shop-tests", "artifact_prefix": "test-results/"}}
