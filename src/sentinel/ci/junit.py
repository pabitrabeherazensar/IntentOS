"""JUnit XML to Sentinel run results (schemas/run-result.v1.json). One candidate per failed test case.

JUnit has no steps or expectations, so they are inferred: steps from the test's printed output when it looks
like steps, expected from "expected ... but was ..." messages. Bug quality depends on what the tests print.
The XML is rejected if it declares a DOCTYPE or entities (entity-expansion attacks) or is too large.
"""
import re
import xml.etree.ElementTree as ET
from pathlib import PurePath

from sentinel.ci.bundle import IMAGES, ext

MAX_XML = 5_000_000
MAX_LOG = 200_000
_STEP = re.compile(r"^\s*(?:step\s*\d+\s*[:.)\-]?\s*|\d+\s*[.)]\s*)?(?P<t>.+)$", re.IGNORECASE)
_IS_STEP = re.compile(r"^\s*(?:step\s*\d+|\d+\s*[.)]|given\b|when\b|then\b|and\b)", re.IGNORECASE)
_EXPECTED = re.compile(r"expected:?\s*[<\[]?(?P<e>.+?)[>\]]?\s+but\s+(?:was|got|found|is)\b", re.IGNORECASE | re.DOTALL)
_ATTACH = re.compile(r"\[\[ATTACHMENT\|([^\]]+)\]\]")


class JUnitError(ValueError):
    pass


def _slug(s: str, n: int = 40) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", s).strip("-")[:n] or "test"


def _first_line(*texts: str) -> str:
    for t in texts:
        for ln in (t or "").splitlines():
            if ln.strip():
                return ln.strip()[:300]
    return ""


def _steps(system_out: str, test_id: str) -> list[str]:
    steps = []
    for ln in system_out.splitlines():
        if _IS_STEP.match(ln) and not _ATTACH.search(ln):
            m = _STEP.match(ln)
            if m and m.group("t").strip():
                steps.append(m.group("t").strip()[:200])
    return steps[:20] or [test_id]


def parse_failures(xml: bytes, environment: str, run_id: str) -> list[dict]:
    """Return [{test_id, run, log_text, system_out}] for failed or errored test cases."""
    if len(xml) > MAX_XML:
        raise JUnitError("The JUnit file is too large (limit 5 MB).")
    if re.search(rb"<!\s*(DOCTYPE|ENTITY)", xml, re.IGNORECASE):
        raise JUnitError("The JUnit file contains a DOCTYPE or entity declaration, which is not allowed.")
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as e:
        raise JUnitError("The JUnit file is not valid XML.") from e
    out = []
    for suite in root.iter("testsuite"):
        started = suite.get("timestamp")
        for tc in suite.findall("testcase"):
            bad = tc.find("failure")
            if bad is None:
                bad = tc.find("error")
            if bad is None or tc.find("skipped") is not None:
                continue
            name, cls = tc.get("name") or "unnamed", tc.get("classname") or ""
            test_id = f"{cls}.{name}" if cls else name
            message, text = bad.get("message") or "", (bad.text or "").strip()
            system_out, system_err = tc.findtext("system-out") or "", tc.findtext("system-err") or ""
            steps = _steps(system_out, test_id)
            m = _EXPECTED.search(f"{message}\n{text}")
            run = {"schema_version": "1.0", "run_id": f"{run_id}-{len(out) + 1}-{_slug(name)}", "test_id": test_id,
                   "spec_ref": None, "environment": environment, "status": "failed", "steps": steps,
                   "failed_step": len(steps),
                   "expected": f"Expected result: {m.group('e').strip()}" if m else f"The test passes: {test_id}",
                   "actual": _first_line(message, text) or bad.get("type") or "The test failed"}
            if started:
                run["started_at"] = started
            log = "\n".join(p for p in (f"{test_id} failed", message, text, system_out, system_err) if p)
            out.append({"test_id": test_id, "run": run, "log_text": log[:MAX_LOG], "system_out": system_out})
    return out


def _flat(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def pick_screenshot(case: dict, files: dict[str, bytes]) -> bytes | None:
    """The attachment marker first, then a file named after the test. Never guesses."""
    images = {k: v for k, v in files.items() if ext(k) in IMAGES}
    for path in _ATTACH.findall(case.get("system_out", "")):
        name = PurePath(path.replace("\\", "/")).name
        if name in images:
            return images[name]
    short = _flat(case["test_id"].rsplit(".", 1)[-1])
    full = _flat(case["test_id"])
    for name, data in images.items():
        flat = _flat(name)
        if len(short) >= 4 and (short in flat or full in flat):
            return data
    return None
