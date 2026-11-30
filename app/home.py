"""One front door: run with  streamlit run app/home.py  (or double-click Start-Sentinel.cmd)."""
import streamlit as st

st.set_page_config(page_title="Sentinel", layout="wide")
nav = st.navigation([st.Page("assistant.py", title="Story and bug assistant", default=True),
                     st.Page("card.py", title="Owner approval card")])
nav.run()
