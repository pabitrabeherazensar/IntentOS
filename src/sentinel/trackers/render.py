"""Render a draft into an issue using the rulebook section 7 templates."""
from pathlib import PurePath


def marker(key: str) -> str:
    return f"<!-- dedupe:{key} -->"


def render_issue(draft: dict) -> dict:
    lines = []
    if draft["kind"] == "bug":
        lines.append(f"Environment: {draft['environment']}")
    lines += [f"Given {g}" for g in draft["given"]]
    lines += [f"When {w}" for w in draft["when"]]
    lines += [f"Then {t}" for t in draft["then"]]
    if draft["kind"] == "bug":
        lines += [f"Actual: {draft['actual']}", f"Severity: {draft['severity']}",
                  "Evidence: " + ", ".join(PurePath(e).name for e in draft.get("evidence", []))]
    lines.append("Source: " + ", ".join(draft["source_refs"]))
    lines.append(f"Spec ref: {draft.get('spec_ref') or 'none'}")
    oq = draft.get("open_questions") or []
    lines.append("Open questions: " + ("; ".join(oq) if oq else "none"))
    lines.append(f"Labels: {', '.join(draft['labels'])}")
    lines.append(marker(draft["dedupe_key"]))
    return {"title": draft["title"], "body": "\n".join(lines), "labels": list(draft["labels"]),
            "dedupe_key": draft["dedupe_key"]}
