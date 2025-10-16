"""
CLI for the rule-based, closed-domain financial chatbot
with optional AI NLU (intent + slots only; all facts come from CSV).

Usage:
  python run_chatbot.py
  python run_chatbot.py --ai auto
  python run_chatbot.py --ai on --csv data/financials_phase1.csv
  python run_chatbot.py --ai auto --faq on   # <-- Strict FAQ mode

Notes:
- AI is used ONLY to parse free-form text into {intent, company, year}.
- All numbers/answers are retrieved deterministically from your CSV.
"""

from pathlib import Path
import argparse
import os
import sys

# Import the engine module so we can toggle flags BEFORE instantiating Engine
try:
    import chatbot.engine as engmod
except ModuleNotFoundError:
    sys.stderr.write("Couldn't import chatbot.engine. Check your project structure/package init.\n")
    sys.exit(1)

from chatbot.engine import Engine  # after we import engmod for flag control

DEFAULT_CSV = Path("data/financials_phase1.csv")

def main():
    parser = argparse.ArgumentParser(description="Financial Chatbot (closed-domain; optional AI NLU + Strict FAQ)")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="Path to financials CSV")
    parser.add_argument("--ai", choices=["auto", "on", "off"], default="auto",
                        help="AI NLU: 'on' (requires OPENAI_API_KEY), 'off', or 'auto' (default)")
    parser.add_argument("--faq", choices=["on", "off"], default="off",
                        help="Strict FAQ mode: exact predefined Q→A ('on'/'off')")
    args = parser.parse_args()

    # Determine AI NLU mode
    api_key = os.getenv("OPENAI_API_KEY")
    if args.ai == "on":
        ai_enabled = bool(api_key)
        if not ai_enabled:
            print("⚠️  --ai on requested but OPENAI_API_KEY is not set. Falling back to rule-based.")
    elif args.ai == "off":
        ai_enabled = False
    else:  # auto
        ai_enabled = bool(api_key)

    # Set engine flags BEFORE creating Engine
    if hasattr(engmod, "USE_AI_NLU"):
        engmod.USE_AI_NLU = ai_enabled
    if hasattr(engmod, "STRICT_FAQ_MODE"):
        engmod.STRICT_FAQ_MODE = (args.faq == "on")

    # Instantiate engine
    csv_path = args.csv
    if not csv_path.exists():
        print(f"❌ CSV not found at: {csv_path.resolve()}")
        sys.exit(1)

    engine = Engine(csv_path)

    # Banner
    print("\nFinancial Chatbot (closed-domain)")
    print("---------------------------------")
    print(f"Data source : {csv_path.resolve()}")
    print(f"AI NLU      : {'ON' if ai_enabled else 'OFF'}"
          f"{' (OPENAI_API_KEY detected)' if ai_enabled else ''}")
    print(f"Strict FAQ  : {'ON' if getattr(engmod, 'STRICT_FAQ_MODE', False) else 'OFF'}")
    print("\nType 'exit' to quit. Try:")
    print(" - Apple revenue")
    print(" - MSFT revenue FY2024")
    print(" - How did Tesla net income change last year?")
    print(" - Apple CFO margin")
    print(" - Tesla assets and liabilities FY2023")
    print(" - Microsoft revenue trend")
    print(" - What is the total revenue?                # (Strict FAQ example)")
    print(" - How has net income changed over the last year?  # (Strict FAQ example)")

    # REPL
    try:
        while True:
            user = input("\nYou: ").strip()
            if user.lower() in {"exit", "quit"}:
                print("Bye!")
                break
            answer = engine.respond(user)
            print("Bot:", answer)
    except (EOFError, KeyboardInterrupt):
        print("\nBye!")

if __name__ == "__main__":
    main()
