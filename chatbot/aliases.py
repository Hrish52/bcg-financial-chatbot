ALIASES = {
    # Apple
    "apple": "AAPL", "aapl": "AAPL", "apple inc": "AAPL", "apple inc.": "AAPL",
    # Microsoft
    "microsoft": "MSFT", "msft": "MSFT", "microsoft corporation": "MSFT",
    # Tesla
    "tesla": "TSLA", "tsla": "TSLA", "tesla inc": "TSLA", "tesla, inc.": "TSLA",
}

def normalize_company(text: str) -> str | None:
    key = (text or "").strip().lower()
    return ALIASES.get(key)