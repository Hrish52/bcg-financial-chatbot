from typing import Optional, Tuple, Dict, Any
import json
from openai import OpenAI

ALLOWED_INTENTS = [
    "total_revenue","net_income_change_yoy","cfo_and_margin",
    "assets_liabilities_leverage","revenue_trend_summary",
    "company_summary"
]

def _build_system_prompt(kb: Dict[str, Any]) -> str:
    tickers = sorted(kb["valid_years"].keys())
    years_per = {t: kb["valid_years"][t] for t in tickers}
    return (
        "You are a strict intent+slot parser for a closed-domain financial bot.\n"
        "Return ONLY JSON with keys: intent, company, year.\n"
        f"Allowed intents: {ALLOWED_INTENTS}.\n"
        f"Allowed tickers: {tickers}.\n"
        f"Valid years per ticker: {years_per}.\n"
        "If company not stated, leave null. If year absent, leave null.\n"
        "Do not invent companies or years outside the lists."
    )

def parse_with_ai(text: str, kb: Dict[str, Any], api_key: str) -> Tuple[Optional[str], Optional[str], Optional[int]]:
    client = OpenAI(api_key=api_key)
    system = _build_system_prompt(kb)
    user = f"User query: {text}\nRespond with JSON like: {{\"intent\":\"...\",\"company\":\"AAPL|MSFT|TSLA|null\",\"year\":2022|null}}"
    resp = client.chat.completions.create(
        model="gpt-4o-mini",  # or the allowed small model
        messages=[{"role":"system","content":system},{"role":"user","content":user}],
        response_format={"type":"json_object"},
        temperature=0
    )
    obj = json.loads(resp.choices[0].message.content)
    intent  = obj.get("intent")
    company = obj.get("company")
    year    = obj.get("year")
    # Hard validation (guardrails)
    if intent not in ALLOWED_INTENTS:
        intent = None
    if company is not None and company not in kb["valid_years"]:
        company = None
    if isinstance(year, int):
        if company and year not in kb["valid_years"][company]:
            year = None
    else:
        year = None
    return intent, company, year