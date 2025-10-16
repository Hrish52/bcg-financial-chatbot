# BCG GenAI — AI-Powered Financial Chatbot (AAPL / MSFT / TSLA)

Closed-domain chatbot that answers financial questions about **Apple (AAPL)**, **Microsoft (MSFT)** and **Tesla (TSLA)** for fiscal years **2022–2024** using a curated CSV (`data/financials_phase1.csv`).  
All numbers are retrieved **only** from the CSV (no web access). Optional AI is used **only** to parse queries (NLU) and to draft summaries from supplied facts.

---

## Quick Start

```bash
# 1) (optional) create a virtual env
pip install -r requirements.txt

# 2) Streamlit UI
streamlit run streamlit_app.py

# 3) Chainlit UI
chainlit run app_chainlit.py -w

# 4) CLI
python run_chatbot.py --ai auto --faq on
To enable AI NLU / summaries, set an API key:

PowerShell: $env:OPENAI_API_KEY = "sk-..."

Or copy .env.example → .env and add OPENAI_API_KEY=...

What You Can Ask
Predefined intents

Revenue — Apple revenue, MSFT revenue FY2024

Net income (YoY change) — How did Tesla net income change last year?

Cash from operations & margin — Apple CFO margin, cash from operations

Assets, liabilities, leverage — Tesla assets and liabilities FY2023

3-year revenue trend — Microsoft revenue trend

Company summary — Apple summary, Summarize Microsoft FY2024

Strict FAQ mode (exact phrases)
When enabled, these are matched before normal parsing:

What is the total revenue?

How has net income changed over the last year?

Out-of-scope guard
If a query isn’t about the dataset topics, the bot replies:

“Sorry, I can only provide information on predefined queries.”

Design Overview
Understanding

Strict FAQ (optional): checks for exact predefined phrases.

AI NLU (optional): with OPENAI_API_KEY, an LLM maps free-form text to {intent, company, year}.
Otherwise, a rule-based parser is used.

Retrieval

Answers (revenue, net income, CFO, assets, liabilities, leverage, trends) are looked up from CSV only.

Summaries

If AI is ON, a short bullet summary is drafted from facts we pass.
If AI is OFF, a deterministic bullet summary is produced.

Conversation State

Remembers last company and year to support follow-ups (e.g., “What about net income?”).

Project Structure
bash
Copy code
chatbot/
  engine.py         # routing, state, strict FAQ, out-of-scope guard, AI summary fallback
  templates.py      # response templates + number formatting
  loader.py         # load CSV + build KB (indexes, latest FY, etc.)
  aliases.py        # company/ticker normalization
  nlu_ai.py         # optional AI intent parser
  summary_ai.py     # optional AI summarizer (facts-only)
data/
  financials_phase1.csv
streamlit_app.py    # Streamlit UI
app_chainlit.py     # Chainlit UI
run_chatbot.py      # CLI runner
run_sanity_check.py # quick validator (companies/years/rows)
requirements.txt
.env.example
Data Schema (CSV)
For each company (AAPL, MSFT, TSLA) and FY (2022–2024):

Company, Ticker, FiscalYear, FiscalPeriodEnd

TotalRevenue, NetIncome, CashFromOperations, TotalAssets, TotalLiabilities

Optional/derived:

NetIncome_YoY_%, NetIncome_YoY_Abs, CFOMargin_%, Leverage

Missing values are returned as “n/a” or handled gracefully.

Limitations
Closed domain: AAPL/MSFT/TSLA only; FY 2022–2024.

No browsing: All values come from the CSV; no external sources.

Earliest FY YoY: Prior-year comparisons may be unavailable for the first year.

AI optional: With AI OFF, phrasing should roughly match the predefined intents.

Strict FAQ: Requires exact phrasing for those examples.

Security
Never commit real keys. Use .env locally and keep only .env.example in the repo.

The chatbot never sends proprietary data to external services beyond the optional NLU/summarizer call, which is gated by your key.
```
