# chatbot/engine.py
"""
Closed-domain financial chatbot engine.

- Answers ONLY from the curated CSV (loaded via load_financials + prepare_kb).
- Supports intents: total_revenue, net_income_change_yoy, cfo_and_margin,
  assets_liabilities_leverage, revenue_trend_summary, company_summary.
- When AI NLU is ON, an LLM is used ONLY to parse {intent, company, year}.
- company_summary uses AI to write bullets if available; otherwise rule-based.
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import os
import re
from typing import Dict, Any, Optional

import pandas as pd

from .aliases import normalize_company
from .templates import TEMPLATES, fmt_mm
from .loader import load_financials, prepare_kb

# ---- Optional AI NLU toggle (only parses intent/company/year; facts still come from CSV)
USE_AI_NLU = False

# ---- Strict FAQ (exact phrase Q→A checked before normal parsing; runners set this)
STRICT_FAQ_MODE = False

# ---- Out-of-scope fixed response
OUT_OF_SCOPE_MESSAGE = "Sorry, I can only provide information on predefined queries."

# ---- Optional AI NLU parser (intent/company/year)
try:
    from .nlu_ai import parse_with_ai  # optional; safe if file exists
except Exception:
    parse_with_ai = None

# ---- Optional AI summarizer for "company_summary" (facts-only prompt)
try:
    from .summary_ai import summarize_company_facts
except Exception:
    summarize_company_facts = None

TICKERS = {"AAPL", "MSFT", "TSLA"}  # extend when you add more
YEAR_RE = re.compile(r"(?:fy\s*)?(20\d{2})", flags=re.IGNORECASE)


@dataclass
class ChatState:
    active_company: Optional[str] = None  # ticker like 'AAPL'
    active_year: Optional[int] = None
    last_intent: Optional[str] = None


class Engine:
    def __init__(self, csv_path: str | Path):
        df = load_financials(csv_path)
        self.kb = prepare_kb(df)
        self.state = ChatState()

    # ---------- parsing ----------
    def parse_year(self, text: str) -> Optional[int]:
        years = [int(m.group(1)) for m in YEAR_RE.finditer(text or "")]
        return years[-1] if years else None

    def parse_company(self, text: str) -> Optional[str]:
        t = (text or "").lower()

        # try alias substrings first (covers "apple inc.", etc.)
        for key in [
            "apple", "apple inc", "apple inc.",
            "microsoft", "microsoft corporation",
            "tesla", "tesla inc", "tesla, inc.",
        ]:
            if key in t:
                tk = normalize_company(key)
                if tk:
                    return tk

        # try exact ticker tokens
        tokens = re.findall(r"[A-Za-z]{1,6}", (text or "").upper())
        for tok in tokens:
            if tok in TICKERS:
                return tok
        return None

    def detect_intent(self, text: str) -> str:
        t = (text or "").lower()
        if any(w in t for w in ["summary", "summarize", "insights", "overview"]):
            return "company_summary"
        if "trend" in t and "revenue" in t:
            return "revenue_trend_summary"
        if any(w in t for w in ["assets", "liabilities", "leverage", "balance sheet"]):
            return "assets_liabilities_leverage"
        if any(w in t for w in ["cfo", "cash from operations", "operating cash flow", "cfo margin"]):
            return "cfo_and_margin"
        if "net income" in t and any(w in t for w in ["change", "yoy", "year over year", "last year"]):
            return "net_income_change_yoy"
        if "revenue" in t:
            return "total_revenue"
        return "total_revenue"

    # ---------- helpers ----------
    def _resolve_company_year(
        self, company: Optional[str], year: Optional[int]
    ) -> tuple[Optional[str], Optional[int], str]:
        ticker = company or self.state.active_company
        if ticker is None:
            return (
                None,
                None,
                "I can answer for Apple (AAPL), Microsoft (MSFT), and Tesla (TSLA). Try “Apple revenue latest”.",
            )
        if ticker not in self.kb["valid_years"]:
            return None, None, f"I don’t have data for {ticker}. I can answer AAPL, MSFT, TSLA."

        years = self.kb["valid_years"][ticker]
        # prefer state year, else latest
        if year is None:
            year = self.state.active_year if self.state.active_year in years else self.kb["latest_year"][ticker]
        if year not in years:
            return (
                None,
                None,
                TEMPLATES["bad_year"].format(company=ticker, year=year, years=", ".join(map(str, years))),
            )
        return ticker, year, ""

    def _get_row(self, ticker: str, year: int) -> Optional[Dict[str, Any]]:
        return self.kb["by_key"].get((ticker, year))

    # ---------- out-of-scope ----------
    def _is_out_of_scope(self, text: str) -> bool:
        """
        Return True if the query doesn't look related to our dataset topics.
        We require at least one finance topic keyword. Company name alone is not enough.
        """
        t = (text or "").lower()
        finance_keywords = [
            "revenue", "net income", "yoy", "year over year",
            "cfo", "operating cash flow", "cash from operations", "cfo margin",
            "assets", "liabilities", "balance sheet", "leverage",
            "trend", "summary", "summarize", "insights", "overview", "margin"
        ]
        return not any(k in t for k in finance_keywords)

    # ---------- summary helpers ----------
    def _build_summary_payload(self, ticker: str, year: int) -> Dict[str, Any]:
        """Collect only the facts we allow the summarizer to use."""
        yrs = self.kb["last3_years"][ticker]
        row = self._get_row(ticker, year)

        prev_years = [y for y in yrs if y < year]
        prev_year = prev_years[-1] if prev_years else None
        prev_row = self._get_row(ticker, prev_year) if prev_year else None

        rev = row.get("Revenue")
        rev_prev = prev_row.get("Revenue") if prev_row else None

        rev_series = []
        for y in yrs[-3:]:
            r = self._get_row(ticker, y)
            if r:
                rev_series.append({"year": int(y), "revenue": r.get("Revenue")})

        return {
            "company": row.get("Company"),
            "ticker": ticker,
            "latest_year": int(year),
            "period_end": row.get("PeriodEnd"),
            "revenue": rev,
            "revenue_prev": rev_prev,
            "net_income": row.get("NetIncome"),
            "net_income_yoy_pct": row.get("NetIncome_YoY_%"),
            "cfo": row.get("CFO"),
            "cfo_margin_pct": row.get("CFOMargin_%"),
            "leverage": row.get("Leverage"),
            "revenue_series": rev_series,
        }

    def _rule_based_summary(self, facts: Dict[str, Any]) -> str:
        """Deterministic summary when AI is OFF (uses only CSV facts)."""
        def fmt(x, pct=False):
            if x is None or (isinstance(x, float) and pd.isna(x)):
                return "n/a"
            return f"{x:.2f}%" if pct else f"{x:,.0f}"

        lines = [f"**{facts['company']} — FY{facts['latest_year']}**"]

        lines.append(
            f"- Revenue {fmt(facts['revenue'])} USD mm; "
            f"Net income {fmt(facts['net_income'])} USD mm; "
            f"CFO {fmt(facts['cfo'])} USD mm."
        )

        rev_yoy_txt = "n/a"
        if facts["revenue"] not in (None, 0) and facts["revenue_prev"] not in (None, 0):
            rev_yoy = (facts["revenue"] / facts["revenue_prev"] - 1) * 100
            rev_yoy_txt = f"{rev_yoy:+.2f}%"
        ni_yoy_txt = (
            "n/a"
            if facts["net_income_yoy_pct"] is None or pd.isna(facts["net_income_yoy_pct"])
            else f"{facts['net_income_yoy_pct']:+.2f}%"
        )
        lines.append(f"- YoY: Revenue {rev_yoy_txt}; Net income {ni_yoy_txt}.")

        lines.append(
            f"- CFO margin {fmt(facts['cfo_margin_pct'], pct=True).replace('%','')}%; "
            f"Leverage {fmt(facts['leverage'])}."
        )

        rs = facts["revenue_series"]
        if len(rs) >= 3:
            r0, r1, r2 = [fmt(x["revenue"]) for x in rs[-3:]]
            y0, y1, y2 = [str(x["year"]) for x in rs[-3:]]
            lines.append(f"- 3-year revenue: {r0} → {r1} → {r2} USD mm (FY{y0}→FY{y2}).")

        return "\n".join(lines)

    # ---------- intent handlers ----------
    def handle_total_revenue(self, ticker: str, year: int, row: Dict[str, Any]) -> str:
        return TEMPLATES["total_revenue"].format(
            company=row["Company"], year=year, revenue=fmt_mm(row.get("Revenue"))
        )

    def handle_net_income_change_yoy(self, ticker: str, year: int, row: Dict[str, Any]) -> str:
        ni = row.get("NetIncome")
        yoy_pct = row.get("NetIncome_YoY_%")
        yoy_abs = row.get("NetIncome_YoY_Abs")
        if pd.isna(yoy_pct) or yoy_pct is None:
            years = self.kb["valid_years"][ticker]
            if year == min(years):
                return f"{row['Company']} net income in FY{year}: {fmt_mm(ni)} USD mm (no prior-year comparison available)."
        return TEMPLATES["net_income_change"].format(
            company=row["Company"],
            year=year,
            ni=fmt_mm(ni),
            ni_yoy_abs=(0 if yoy_abs is None or pd.isna(yoy_abs) else yoy_abs),
            ni_yoy_pct=(0 if yoy_pct is None or pd.isna(yoy_pct) else yoy_pct),
        )

    def handle_cfo_and_margin(self, ticker: str, year: int, row: Dict[str, Any]) -> str:
        cfo = row.get("CFO")
        margin = row.get("CFOMargin_%")
        if margin is None or pd.isna(margin):
            rev = row.get("Revenue")
            margin = (cfo / rev * 100) if (rev not in (None, 0) and not pd.isna(rev) and not pd.isna(cfo)) else None
        if margin is None or pd.isna(margin):
            margin = float("nan")
        return TEMPLATES["cfo_and_margin"].format(
            company=row["Company"], year=year, cfo=fmt_mm(cfo), cfo_margin=(0 if pd.isna(margin) else round(margin, 2))
        )

    def handle_assets_liabilities_leverage(self, ticker: str, year: int, row: Dict[str, Any]) -> str:
        lev = row.get("Leverage")
        lev_val = lev if lev is not None and not pd.isna(lev) else float("nan")
        return TEMPLATES["assets_liabs_lev"].format(
            company=row["Company"],
            year=year,
            assets=fmt_mm(row.get("Assets")),
            liabs=fmt_mm(row.get("Liabilities")),
            lev=lev_val,
        )

    def handle_revenue_trend_summary(self, ticker: str) -> str:
        yrs = self.kb["last3_years"][ticker]
        if not yrs:
            return f"No revenue data found for {ticker}."
        if len(yrs) < 3:
            vals = [self._get_row(ticker, y)["Revenue"] for y in yrs]
            return (
                f"{ticker} revenue trend ({'→'.join(map(str, yrs))}): "
                + " → ".join(fmt_mm(v) for v in vals)
                + " USD mm."
            )
        y0, y1, y2 = yrs[-3], yrs[-2], yrs[-1]
        r0 = self._get_row(ticker, y0)["Revenue"]
        r1 = self._get_row(ticker, y1)["Revenue"]
        r2 = self._get_row(ticker, y2)["Revenue"]
        return TEMPLATES["revenue_trend"].format(
            company=self._get_row(ticker, y2)["Company"], y0=y0, y2=y2, r0=fmt_mm(r0), r1=fmt_mm(r1), r2=fmt_mm(r2)
        )

    def handle_company_summary(self, ticker: str, year: int) -> str:
        """Use AI summary when toggled; otherwise rule-based bullets."""
        facts = self._build_summary_payload(ticker, year)

        # AI ON: reuse the same toggle (USE_AI_NLU) + require API key and module
        if USE_AI_NLU and summarize_company_facts and os.getenv("OPENAI_API_KEY"):
            try:
                return summarize_company_facts(facts)
            except Exception:
                # Any issue → safe fallback
                pass

        # Rule-based fallback
        return self._rule_based_summary(facts)

    # ---------- strict FAQ helpers ----------
    def _normalize(self, text: str) -> str:
        t = (text or "").lower()
        return re.sub(r"[^a-z0-9 ]+", "", t).strip()

    def _update_state(self, ticker: str, year: int, intent: str):
        self.state.active_company = ticker
        self.state.active_year = year
        self.state.last_intent = intent

    def try_faq(self, user_text: str):
        """
        Strict, predefined Q→A. Returns a response string if matched; otherwise None.
        Uses current context (last company/year) or defaults to latest FY.
        """
        if not STRICT_FAQ_MODE:
            return None

        norm = self._normalize(user_text)

        def _ctx():
            # Resolve context (may default to latest FY if company is already set)
            tkr, yr, err = self._resolve_company_year(None, None)
            if err:
                # Return explicit error instead of passing a string as 'row'
                return None, None, None, err
            row = self._get_row(tkr, yr)
            if not row:
                years = ", ".join(map(str, self.kb["valid_years"][tkr]))
                return None, None, None, TEMPLATES["not_found"].format(company=tkr, year=yr, years=years)
            return tkr, yr, row, None

        # 1) Exact phrase: "What is the total revenue?"
        if norm == "what is the total revenue":
            tkr, yr, row, err = _ctx()
            if err:
                return err
            msg = self.handle_total_revenue(tkr, yr, row)
            self._update_state(tkr, yr, "total_revenue")
            return msg

        # 2) Exact phrase: "How has net income changed over the last year?"
        if norm == "how has net income changed over the last year":
            tkr, yr, row, err = _ctx()
            if err:
                return err
            msg = self.handle_net_income_change_yoy(tkr, yr, row)
            self._update_state(tkr, yr, "net_income_change_yoy")
            return msg

        # Add more strict phrases here if you like...
        return None

    # ---------- main entry ----------
    def respond(self, user_text: str) -> str:
        # 1) Strict FAQ rules (exact-phrase matches) take precedence
        faq_msg = self.try_faq(user_text)
        if faq_msg is not None:
            return faq_msg

        # 2) Out-of-scope guard (before any parsing)
        if self._is_out_of_scope(user_text):
            return OUT_OF_SCOPE_MESSAGE

        # 3) Parse with AI NLU if enabled and available; otherwise rule-based
        intent: Optional[str] = None
        company: Optional[str] = None
        year: Optional[int] = None

        if USE_AI_NLU and parse_with_ai and os.getenv("OPENAI_API_KEY"):
            try:
                ai_intent, ai_company, ai_year = parse_with_ai(user_text, self.kb, os.getenv("OPENAI_API_KEY"))
                intent = ai_intent
                company = ai_company
                year = ai_year
            except Exception:
                # fall back silently to rule-based
                pass

        intent = intent or self.detect_intent(user_text)
        company = company or self.parse_company(user_text)
        year = year or self.parse_year(user_text)

        ticker, year, err = self._resolve_company_year(company, year)
        if err:
            return err

        row = self._get_row(ticker, year)
        if not row:
            years = ", ".join(map(str, self.kb["valid_years"][ticker]))
            return TEMPLATES["not_found"].format(company=ticker, year=year, years=years)

        # dispatch
        if intent == "total_revenue":
            msg = self.handle_total_revenue(ticker, year, row)
        elif intent == "net_income_change_yoy":
            msg = self.handle_net_income_change_yoy(ticker, year, row)
        elif intent == "cfo_and_margin":
            msg = self.handle_cfo_and_margin(ticker, year, row)
        elif intent == "assets_liabilities_leverage":
            msg = self.handle_assets_liabilities_leverage(ticker, year, row)
        elif intent == "revenue_trend_summary":
            msg = self.handle_revenue_trend_summary(ticker)
        elif intent == "company_summary":
            msg = self.handle_company_summary(ticker, year)
        else:
            msg = (
                "Sorry, I can answer revenue, net income change, CFO & margin, "
                "assets/liabilities/leverage, revenue trend, and company summary."
            )

        # update state for follow-ups
        self.state.active_company = ticker
        self.state.active_year = year
        self.state.last_intent = intent
        return msg