from typing import Dict, Any, Optional
import json, os
from openai import OpenAI

def summarize_company_facts(facts: Dict[str, Any],
                            api_key: Optional[str] = None,
                            model: Optional[str] = None) -> str:
    """
    Summarize ONLY what's in `facts`. No external knowledge.
    facts is small JSON: company, ticker, latest_year, period_end,
    revenue, revenue_prev, net_income, net_income_yoy_pct, cfo,
    cfo_margin_pct, leverage, revenue_series (list of {year,revenue}).
    """
    api_key = api_key or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY missing")
    client = OpenAI(api_key=api_key)
    model = model or os.getenv("SUMMARY_MODEL", "gpt-4o-mini")

    system = (
        "You are a cautious financial summarizer. Use ONLY the JSON facts provided. "
        "Do NOT add external data or guesses. Keep it concise (3–5 bullets). "
        "Units are USD millions unless stated. If a field is null, skip it."
    )
    user = (
        "Summarize these facts in 3–5 concise bullets, plain English. "
        "Mention the fiscal year and any YoY and margin info if present. "
        "JSON facts:\n" + json.dumps(facts, ensure_ascii=False)
    )

    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        response_format={"type": "text"},
        messages=[{"role":"system","content":system},
                  {"role":"user","content":user}]
    )
    return resp.choices[0].message.content.strip()