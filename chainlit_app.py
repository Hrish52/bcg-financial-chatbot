# app_chainlit.py — Chainlit UI for the closed-domain financial chatbot
import os
from pathlib import Path
import chainlit as cl

# Optional: load .env if present
try:
    from dotenv import load_dotenv
    load_dotenv(override=True)
except Exception:
    pass

from chatbot.engine import Engine
import chatbot.engine as engmod  # to toggle module-level flags

DEFAULT_CSV = "data/financials_phase1.csv"

def _should_use_ai(ai_mode: str) -> bool:
    key = os.getenv("OPENAI_API_KEY")
    if ai_mode == "on":
        return bool(key)
    if ai_mode == "off":
        return False
    # auto
    return bool(key)

async def _init_engine(csv_path: str, ai_mode: str, faq_mode: str):
    # Toggle flags BEFORE creating Engine
    engmod.USE_AI_NLU = _should_use_ai(ai_mode)
    engmod.STRICT_FAQ_MODE = (faq_mode == "on")
    eng = Engine(Path(csv_path))

    cl.user_session.set("engine", eng)
    cl.user_session.set("csv_path", csv_path)
    cl.user_session.set("ai_mode", ai_mode)
    cl.user_session.set("faq_mode", faq_mode)

@cl.on_chat_start
async def on_chat_start():
    # Chat settings (left panel)
    settings = await cl.ChatSettings(
        [
            cl.input_widget.TextInput(id="csv_path", label="CSV path", initial=DEFAULT_CSV),
            cl.input_widget.Select(id="ai_mode", label="AI NLU", values=["auto", "on", "off"], initial_index=0),
            cl.input_widget.Select(id="faq_mode", label="Strict FAQ mode", values=["off", "on"], initial_index=0),
        ]
    ).send()

    csv_path = settings.get("csv_path") or DEFAULT_CSV
    ai_mode  = settings.get("ai_mode")  or "auto"
    faq_mode = settings.get("faq_mode") or "off"

    try:
        await _init_engine(csv_path, ai_mode, faq_mode)
        await cl.Message(
            content=(
                f"**Financial Chatbot** ready.\n\n"
                f"- Data: `{csv_path}`\n"
                f"- AI NLU: **{'ON' if engmod.USE_AI_NLU else 'OFF'}**\n"
                f"- Strict FAQ: **{'ON' if engmod.STRICT_FAQ_MODE else 'OFF'}**\n\n"
                "**Try:**\n"
                "- *Apple revenue*\n"
                "- *MSFT revenue FY2024*\n"
                "- *How did Tesla net income change last year?*\n"
                "- *Apple CFO margin*\n"
                "- *Tesla assets and liabilities FY2023*\n"
                "- *Microsoft revenue trend*\n"
                "- *Apple summary*\n"
                "\n**Strict FAQ examples (exact phrases):**\n"
                "- *What is the total revenue?*\n"
                "- *How has net income changed over the last year?*"
            )
        ).send()
    except Exception as e:
        await cl.Message(content=f"❌ Could not load CSV: `{csv_path}`\n\n{e}").send()

@cl.on_settings_update
async def on_settings_update(settings: dict):
    """Hot-reload engine when user changes CSV path, AI mode, or FAQ mode."""
    csv_path = settings.get("csv_path") or cl.user_session.get("csv_path", DEFAULT_CSV)
    ai_mode  = settings.get("ai_mode")  or cl.user_session.get("ai_mode", "auto")
    faq_mode = settings.get("faq_mode") or cl.user_session.get("faq_mode", "off")
    try:
        await _init_engine(csv_path, ai_mode, faq_mode)
        await cl.Message(
            content=(
                f"🔄 Settings updated.\n"
                f"- Data: `{csv_path}`\n"
                f"- AI NLU: **{'ON' if engmod.USE_AI_NLU else 'OFF'}**\n"
                f"- Strict FAQ: **{'ON' if engmod.STRICT_FAQ_MODE else 'OFF'}**"
            )
        ).send()
    except Exception as e:
        await cl.Message(content=f"❌ Could not load CSV: `{csv_path}`\n\n{e}").send()

@cl.on_message
async def on_message(msg: cl.Message):
    eng = cl.user_session.get("engine")  # type: ignore
    if eng is None:
        await cl.Message(content="Engine not initialized. Check your settings.").send()
        return

    answer = eng.respond(msg.content)
    await cl.Message(content=answer).send()