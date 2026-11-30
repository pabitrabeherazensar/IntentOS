"""Owner approval card. Run: streamlit run app/card.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import streamlit as st  # noqa: E402

from sentinel.config import load_project  # noqa: E402
from sentinel.env import make_owner  # noqa: E402
from sentinel.guardrails.killswitch import ActionBlocked  # noqa: E402
from sentinel.executor import WriteBlocked  # noqa: E402

PROJECT = "demo"
st.title("Sentinel: owner approval card")

owner, queue, audit = make_owner(PROJECT)
cfg = load_project(PROJECT)
if "owner_name" not in st.session_state:
    st.session_state.owner_name = "domain-owner"
st.sidebar.text_input("Approving as", key="owner_name")
st.sidebar.metric("Kill switch", "ON (all actions blocked)" if cfg["kill_switch"] else "off")
st.sidebar.caption("Flags attach to work items, never to people.")

items = queue.pending(cfg["thresholds"]["approval_expiry_days"])
st.subheader(f"{len(items)} item(s) waiting")
if not items:
    st.info("Nothing waiting. Run `python -m sentinel.demo` to produce items.")

for it in items:
    d, f = it["draft"], it.get("finding")
    with st.container(border=True):
        st.markdown(f"### {d['title']}  \n`{d['kind']}` · {it['item_id']} · labels: {', '.join(d['labels'])}"
                    + (f" · requested by {it['requested_by']}" if it.get("requested_by") else ""))
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Given** " + "; ".join(d["given"]))
            st.markdown("**When** " + "; ".join(d["when"]))
            st.markdown("**Then** " + "; ".join(d["then"]))
            if d["kind"] == "bug":
                st.markdown(f"**Actual** {d['actual']} · **Severity** {d['severity']} · **Env** {d['environment']}")
            for q in d.get("open_questions", []):
                st.warning(q)
        with c2:
            st.markdown("**Source** " + ", ".join(d["source_refs"]))
            if f:
                st.markdown(f"**Finding** {f['classification']} · confidence {f['confidence']} · cites {', '.join(f['baseline_refs']) or 'none'}")
                for e in f["evidence"]:
                    st.caption(e)
                imp = f.get("impact_days")
                st.markdown(f"**Impact** {imp['value']} days (median of {', '.join(imp['inputs'])})" if imp
                            else "**Impact** not estimated")
            for ev in d.get("evidence", []):
                p = Path(__file__).resolve().parents[1] / ev
                if ev.endswith(".png") and p.exists():
                    st.image(str(p), caption=ev)
                elif ev.endswith(".log") and Path(ev).exists():
                    st.code(Path(ev).read_text(encoding="utf-8"))
        new_title = st.text_input("Edit title", d["title"], key=f"t-{it['item_id']}")
        a, e, r = st.columns(3)
        who = st.session_state.owner_name
        try:
            if a.button("Approve", key=f"a-{it['item_id']}") or e.button("Approve with edit", key=f"e-{it['item_id']}"):
                edits = {"title": new_title} if new_title != d["title"] else None
                res = owner.approve(it["item_id"], who, edits)
                if res.status == "duplicate":
                    st.warning(f"Already exists: {res.issue_id}. No second issue created.")
                else:
                    st.success(f"Created {res.issue_id}")
            if r.button("Reject", key=f"r-{it['item_id']}"):
                owner.reject(it["item_id"], who)
                st.info("Rejected. Nothing was written.")
        except (ActionBlocked, WriteBlocked) as ex:
            st.error(f"Blocked: {ex}")

with st.expander("History"):
    for it in queue.all():
        if it["status"] != "pending":
            st.write(f"{it['item_id']} · {it['draft']['title']} · {it['status']} · {it.get('result') or ''}")
