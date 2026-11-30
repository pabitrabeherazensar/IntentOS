"""Render a screenshot of the synthetic demo page for each failed run. Run: py scripts/make_screenshots.py"""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data" / "synthetic" / "runs"

PAGE = """<html><body style="font-family:sans-serif;margin:24px">
<h2>Demo Shop (synthetic)</h2><p>Test: {test}</p><p>Step {step}: {when}</p>
<div style="border:2px solid #c00;padding:12px;color:#c00">Actual: {actual}</div>
<div style="border:2px solid #080;padding:12px;color:#080;margin-top:8px">Expected: {expected}</div>
</body></html>"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 640, "height": 320})
        for f in sorted(RUNS.glob("R-*.json")):
            r = json.loads(f.read_text(encoding="utf-8"))
            if r["status"] != "failed":
                continue
            page.set_content(PAGE.format(test=r["test_id"], step=r["failed_step"],
                                         when=r["steps"][r["failed_step"] - 1],
                                         actual=r["actual"], expected=r["expected"]))
            out = ROOT / r["screenshot"]
            out.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out))
        b.close()


if __name__ == "__main__":
    main()
