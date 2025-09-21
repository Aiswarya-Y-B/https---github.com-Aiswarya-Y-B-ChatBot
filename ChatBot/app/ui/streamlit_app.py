# app/ui/streamlit_app.py
import os
import requests
import pandas as pd
import streamlit as st
from dotenv import load_dotenv, find_dotenv

# --- Load .env once, then read API_BASE ---
load_dotenv(find_dotenv(), override=False)  # does nothing if .env not present
DEFAULT_API = os.getenv("API_BASE", "http://localhost:8000")

# Keep an editable copy in session state so user can change it from the sidebar
if "api_base" not in st.session_state:
    st.session_state.api_base = DEFAULT_API


def api_url(path: str) -> str:
    base = st.session_state.api_base.rstrip("/")
    return f"{base}{path}"


st.set_page_config(page_title="AU News Highlights", layout="wide")
st.title("🇦🇺 Daily News Highlights")

with st.sidebar:
    st.header("Controls")

    # Allow inline override of API_BASE (handy if API runs on a different port, e.g., 8900)
    st.text_input("API base URL", key="api_base", placeholder="http://localhost:8000")
    st.caption(f"Using API: {st.session_state.api_base}")

    if st.button("Run Ingest Now"):
        try:
            r = requests.post(api_url("/ingest"), timeout=60)
            r.raise_for_status()
            st.success(r.json())
        except Exception as e:
            st.error(f"Ingest failed: {e}")

    if st.button("Build/Refresh Index"):
        try:
            r = requests.post(api_url("/index"), timeout=60)
            r.raise_for_status()
            st.success(r.json())
        except Exception as e:
            st.error(f"Index build failed: {e}")

# Fetch and show highlights
try:
    r = requests.get(api_url("/highlights"), timeout=30)
    r.raise_for_status()
    if isinstance(r.json(), list) and r.json():
        df = pd.DataFrame(r.json())
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No highlights yet. Click **Run Ingest Now** and then **Build/Refresh Index**.")
except Exception as e:
    st.warning(f"Unable to reach API at {st.session_state.api_base}. Error: {e}")

st.header("Ask the Chatbot")
q = st.text_input("Your question about today's highlights")
if st.button("Ask") and q:
    try:
        res = requests.get(api_url("/chat"), params={"q": q}, timeout=60).json()
        st.subheader("Answer")
        st.write(res.get("answer", ""))
        st.subheader("Sources")
        for c in res.get("contexts", []):
            st.markdown(f"- [{c['title']}]({c['url']}) — {c['source']}")
    except Exception as e:
        st.error(f"Chat request failed: {e}")
