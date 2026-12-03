"""Check the CI setup (SPEC-15):  sentinel-ci-check

Reads the most recent failed runs and prints run ids and counts only: how many failed tests, how many have a
screenshot. It never prints log text or the token.
"""
import os
import sys
from pathlib import Path

from sentinel.ci.bundle import BundleError
from sentinel.ci.client import CIError
from sentinel.ci.config import CIConfigError
from sentinel.ci.junit import JUnitError, parse_failures, pick_screenshot


def run_check(setup, out=print) -> list[tuple[str, bool, str]]:
    """Return [(run id, ok, detail)]. Raises CIConfigError or CIError if the CI system cannot be reached."""
    provider, opts = setup.build()
    results = []
    for b in provider.failed_runs(opts["since"], min(opts["max_runs"], 3)):
        if b.error or not b.junit:
            detail = b.error or "No JUnit XML found."
            out(f"{b.run_id}: {detail}")
            results.append((b.run_id, False, detail))
            continue
        try:
            cases = [c for xml in b.junit for c in parse_failures(xml, "check", b.run_id)]
        except JUnitError as e:
            out(f"{b.run_id}: {e}")
            results.append((b.run_id, False, str(e)))
            continue
        shots = sum(1 for c in cases if pick_screenshot(c, b.files))
        detail = f"{len(cases)} failed test(s), {shots} with a screenshot"
        out(f"{b.run_id}: {detail}")
        results.append((b.run_id, True, detail))
    if not results:
        out("No failed runs in the lookback window. The connection works.")
        results.append(("runs", True, "none in the lookback window"))
    return results


def check_main() -> None:
    from sentinel import env

    os.environ.setdefault("SENTINEL_HOME", str(env.home() or Path.cwd() / ".sentinel"))
    setup = env.make_ci(os.environ.get("SENTINEL_PROJECT", "project"))
    try:
        results = run_check(setup)
    except (CIConfigError, CIError, BundleError) as e:
        sys.exit(str(e))
    sys.exit(0 if all(ok for _, ok, _ in results) else 1)
