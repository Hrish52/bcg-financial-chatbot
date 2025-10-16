# app.py — Streamlit UI for the closed-domain financial chatbot
import os
from pathlib import Path
import streamlit as st

# Optional: load .env if present (safe no-op if not installed)
try:
    from dotenv import load_dotenv
    load_dotenv(override=True)
except Exception:
    pass

from chatbot.engine import Engine
import chatbot.engine as engmod  # to toggle module-level flags

DEFAULT_CSV = Path("data/financials_phase1.csv")

st.set_page_config(page_title="Financial Chatbot", page_icon="💬", layout="centered")

# ---------- Sidebar: settings ----------
st.sidebar.title("Settings")
csv_path = st.sidebar.text_input("CSV path", value=str(DEFAULT_CSV))

ai_mode = st.sidebar.selectbox("AI NLU", options=["auto", "on", "off"], index=0)
faq_mode = st.sidebar.checkbox("Strict FAQ mode (exact predefined Q→A)", value=False)

# Let users clear the chat quickly
if st.sidebar.button("Clear chat history"):
    st.session_state.pop("messages", None)
    st.rerun()

# Read API key from env or Streamlit secrets
api_key = os.getenv("OPENAI_API_KEY") or st.secrets.get("OPENAI_API_KEY", None)

if ai_mode == "on" and not api_key:
    st.sidebar.warning("OPENAI_API_KEY not found; AI NLU will be OFF.")

use_ai = bool(api_key) if ai_mode == "auto" else (ai_mode == "on" and bool(api_key))

# Apply toggles BEFORE the engine is created/cached
if hasattr(engmod, "USE_AI_NLU"):
    engmod.USE_AI_NLU = use_ai
if hasattr(engmod, "STRICT_FAQ_MODE"):
    engmod.STRICT_FAQ_MODE = bool(faq_mode)

# ---------- App header ----------
st.title("💬 Financial Chatbot")
st.caption("Closed-domain: answers only from your curated CSV (AAPL/MSFT/TSLA, FY 2022–2024).")

# ---------- Engine init (cache across reruns) ----------
@st.cache_resource(show_spinner=False)
def get_engine(csv_file: str):
    return Engine(Path(csv_file))

# Initialize engine with error handling
engine = None
err = None
try:
    engine = get_engine(csv_path)
except Exception as e:
    err = str(e)

# ---------- Chat state ----------
if "messages" not in st.session_state:
    st.session_state.messages = []
if "active_company" not in st.session_state:
    st.session_state.active_company = None
if "active_year" not in st.session_state:
    st.session_state.active_year = None

# ---------- Helper to render messages ----------
def render_messages():
    for role, content in st.session_state.messages:
        with st.chat_message(role):
            st.markdown(content)

# ---------- Body ----------
if err:
    st.error(f"Could not load CSV: {err}")
    st.stop()

# Tips / examples (includes Strict FAQ examples)
with st.expander("Examples", expanded=False):
    st.markdown(
        "- **Apple revenue**\n"
        "- **MSFT revenue FY2024**\n"
        "- **How did Tesla net income change last year?**\n"
        "- **Apple CFO margin**\n"
        "- **Tesla assets and liabilities FY2023**\n"
        "- **Microsoft revenue trend**\n"
        "- **What is the total revenue?** *(Strict FAQ)*\n"
        "- **How has net income changed over the last year?** *(Strict FAQ)*"
    )

# Show current modes
st.info(
    f"AI NLU: {'ON' if use_ai else 'OFF'}  "
    f"• FAQ: {'ON' if getattr(engmod, 'STRICT_FAQ_MODE', False) else 'OFF'}  "
    f"• Data: `{csv_path}`"
)

# Render history
render_messages()

# Chat input
user_text = st.chat_input("Ask about AAPL / MSFT / TSLA (FY 2022–2024)…")
if user_text:
    st.session_state.messages.append(("user", user_text))
    with st.chat_message("user"):
        st.markdown(user_text)

    # Get bot answer
    answer = engine.respond(user_text)
    st.session_state.active_company = engine.state.active_company
    st.session_state.active_year = engine.state.active_year

    with st.chat_message("assistant"):
        st.markdown(answer)

    st.session_state.messages.append(("assistant", answer))