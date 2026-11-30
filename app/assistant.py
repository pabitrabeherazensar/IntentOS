"""Story and bug assistant for PM, PO and BA. Run via app/home.py (or: streamlit run app/assistant.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import streamlit as st  # noqa: E402

from sentinel.config import load_project  # noqa: E402
from sentinel.env import make_assistant  # noqa: E402

PROJECT = "demo"
st.title("Story and bug assistant")
st.caption("Paste a discussion to get a story, or upload a failed test run to get a bug. "
           "You review and edit the draft, then send it to the owner for approval. Nothing is created until the owner approves.")

if "assistant" not in st.session_state:
    st.session_state.assistant, _q, _a, st.session_state.offline = make_assistant(PROJECT)
    st.session_state.reply = None
a = st.session_state.assistant

if st.session_state.offline:
    st.warning("Demo model: it only understands the demo examples (single sign-on, saved cards, the demo login bug). "
               "Other text will mostly get a question back. A real model is switched on in the settings later.")

user = st.sidebar.text_input("Your name", key="user_name", placeholder="e.g. Anna (PM)")
st.sidebar.metric("Kill switch", "ON" if load_project(PROJECT)["kill_switch"] else "off")
st.sidebar.caption("Your name is saved with the request so the owner knows who asked. It is not used to score anyone.")

mode = st.radio("What do you want to do?", ["New story", "Report a bug"], horizontal=True)

if mode == "New story":
    text = st.text_area("Paste the discussion, email or notes", height=160,
                        placeholder="e.g. We agreed to support saved cards at checkout so customers do not retype details.")
    source = st.text_input("Where is this from? (optional link or name)", placeholder="e.g. a Teams thread link")
    if st.button("Draft story", type="primary", disabled=not user):
        with st.spinner("Reading it against the contract..."):
            st.session_state.reply = a.story_from_text(user, text, source)
else:
    run_file = st.file_uploader("Run result file (JSON from your test tool)", type=["json"])
    shot = st.file_uploader("Screenshot of the failure", type=["png", "jpg", "jpeg"])
    log = st.file_uploader("Log file", type=["log", "txt"])
    if st.button("Draft bug", type="primary", disabled=not (user and run_file)):
        with st.spinner("Building the bug from the run..."):
            st.session_state.reply = a.bug_from_run_file(
                user, run_file.getvalue(), shot.getvalue() if shot else None,
                log.getvalue().decode("utf-8", "replace") if log else None)
if not user:
    st.info("Enter your name in the sidebar to start.")

r = st.session_state.reply
if r:
    {"draft": st.success, "paused": st.warning, "needs_info": st.info, "covered": st.info,
     "no_bug": st.info, "invalid": st.error}[r.status](r.message)
    if r.status == "paused" and st.button("I confirm: continue"):
        a.resume(user, human_ok=True)
        st.session_state.reply = None
        st.rerun()
    for d in r.drafts:
        did = d["draft_id"]
        with st.container(border=True):
            st.markdown(f"**{d['kind'].title()} draft** · labels: {', '.join(d['labels'])} · source: {', '.join(d['source_refs'])}")
            title = st.text_input("Title", d["title"], key=f"title-{did}")
            given = st.text_area("Given (one per line)", "\n".join(d["given"]), key=f"g-{did}")
            when = st.text_area("When (one per line)", "\n".join(d["when"]), key=f"w-{did}")
            then = st.text_area("Then (one per line)", "\n".join(d["then"]), key=f"t-{did}")
            sev = None
            if d["kind"] == "bug":
                sev = st.selectbox("Severity", ["critical", "major", "minor"],
                                   ["critical", "major", "minor"].index(d["severity"]), key=f"s-{did}")
                st.markdown(f"**Actual result:** {d['actual']}  \n**Environment:** {d['environment']}")
                for ev in d["evidence"]:
                    if ev.endswith((".png", ".jpg")) and Path(ev).exists():
                        st.image(ev, caption="Screenshot")
                    elif ev.endswith(".log") and Path(ev).exists():
                        st.code(Path(ev).read_text(encoding="utf-8"), language=None)
            for q in d.get("open_questions", []):
                st.warning(q)
            if d["kind"] == "story" and r.finding:
                imp = r.finding.get("impact_days")
                if imp:
                    st.caption(f"Estimated impact if new scope: {imp['value']} days (median of {', '.join(imp['inputs'])}).")
            if st.button("Send for approval", key=f"send-{did}", disabled=not user):
                lines = lambda s: [x.strip() for x in s.splitlines() if x.strip()]  # noqa: E731
                changes = {k: v for k, v in {"title": title, "given": lines(given), "when": lines(when),
                                             "then": lines(then), **({"severity": sev} if sev else {})}.items()
                           if v != d[k]}
                try:
                    final = a.edit(user, d, changes) if changes else d
                    item_id = a.submit(user, final)
                    st.success(f"Sent to the owner as {item_id}. The owner approves it on the Owner card page.")
                except ValueError as e:
                    st.error(str(e))
