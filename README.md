# BCG GenAI — AI-Powered Financial Chatbot (AAPL · MSFT · TSLA)

A **closed-domain** chatbot that answers financial questions about **Apple (AAPL)**, **Microsoft (MSFT)**, and **Tesla (TSLA)** for fiscal years **2022–2024** using a curated CSV (`data/financials_phase1.csv`).  
All numbers are retrieved **only** from the CSV (no web access). Optional AI is used **only** to help parse queries (NLU) and to draft summaries from supplied facts.

---

## 🚀 Quick Start

```bash
# 0) (optional) create & activate a virtual env, then:
pip install -r requirements.txt
```

### Streamlit UI
```bash
streamlit run streamlit_app.py
```

### Chainlit UI
```bash
chainlit run app_chainlit.py -w
```

### CLI
```bash
python run_chatbot.py --ai auto --faq on
```

> **Enable AI (optional):** set an OpenAI key.  
> **PowerShell (Windows):**  
> `$env:OPENAI_API_KEY = "sk-REPLACE_WITH_YOUR_KEY"`  
> **macOS/Linux:**  
> `export OPENAI_API_KEY="sk-REPLACE_WITH_YOUR_KEY"`  
> Or copy `.env.example` → `.env` and add `OPENAI_API_KEY=...`.

---

## 🧠 What You Can Ask

**Predefined intents**
- **Revenue** — `Apple revenue`, `MSFT revenue FY2024`
- **Net income (YoY change)** — `How did Tesla net income change last year?`
- **Cash from operations & margin** — `Apple CFO margin`, `cash from operations`
- **Assets, liabilities, leverage** — `Tesla assets and liabilities FY2023`
- **3-year revenue trend** — `Microsoft revenue trend`
- **Company summary** — `Apple summary`, `Summarize Microsoft FY2024`

**Strict FAQ mode (exact phrases)**  
When enabled, these are matched *before* normal parsing:
- `What is the total revenue?`
- `How has net income changed over the last year?`

**Out-of-scope guard**  
If a query isn’t about the dataset topics, the bot replies:
> *“Sorry, I can only provide information on predefined queries.”*

---

## 🏗️ Design Overview

1. **Understanding**
   - **Strict FAQ (optional):** checks for exact predefined phrases first.
   - **AI NLU (optional):** with `OPENAI_API_KEY`, an LLM maps free-form text to `{intent, company, year}`.  
     Otherwise, a rule-based parser is used.

2. **Retrieval**
   - Answers (revenue, net income, CFO, assets, liabilities, leverage, trends) are looked up from **CSV only**.

3. **Summaries**
   - If AI is **ON**, a short bullet summary is drafted **from facts we pass**.  
   - If AI is **OFF**, a deterministic bullet summary is produced.

4. **Conversation State**
   - Remembers last **company** and **year** to support follow-ups (e.g., “What about net income?”).

---

## 🗂️ Project Structure

```
chatbot/
  engine.py         # routing, state, strict FAQ, out-of-scope guard, AI summary fallback
  templates.py      # response templates + number formatting
  loader.py         # load CSV + build KB (indexes, latest FY, etc.)
  aliases.py        # company/ticker normalization
  nlu_ai.py         # optional AI intent parser (NLU-only)
  summary_ai.py     # optional AI summarizer (facts-only)
data/
  financials_phase1.csv
streamlit_app.py    # Streamlit UI
app_chainlit.py     # Chainlit UI
run_chatbot.py      # CLI runner
run_sanity_check.py # quick validator (companies/years/rows)
requirements.txt
.env.example
```

---

## 📄 Data Schema (CSV)

For each company (AAPL, MSFT, TSLA) and FY (2022–2024):

- `Company`, `Ticker`, `FiscalYear`, `FiscalPeriodEnd`
- `TotalRevenue`, `NetIncome`, `CashFromOperations`, `TotalAssets`, `TotalLiabilities`

Derived/optional (used when present or computable):
- `NetIncome_YoY_%`, `NetIncome_YoY_Abs`, `CFOMargin_%`, `Leverage`

Missing values are returned as **“n/a”** or handled gracefully.

---

## ⚙️ Modes & Toggles

- **AI NLU:** `on | off | auto`  
  Helps interpret free-form phrasing; **all numbers still come from the CSV**.
- **Strict FAQ:** `on | off`  
  Routes exact phrases (e.g., “What is the total revenue?”) before normal parsing.

Both are available in CLI (`--ai`, `--faq`) and in the Streamlit/Chainlit UIs (sidebar/settings).

---

## ✅ Sanity Check (optional)

```bash
python run_sanity_check.py
# prints number of rows, companies, and years detected in data/financials_phase1.csv
```

---

## 🔧 Dev Notes

### Add another company or year
1. Append rows to `data/financials_phase1.csv` with the same schema.  
2. (If adding a new ticker) update `TICKERS` and aliases in `chatbot/engine.py` / `chatbot/aliases.py`.  
3. Run `python run_sanity_check.py`.

### Extend intents
- Add detection in `Engine.detect_intent()`, and a handler `handle_<intent>()`.
- Add a template in `chatbot/templates.py`.

---

## ⚠️ Limitations

- **Closed domain:** AAPL/MSFT/TSLA only; FY **2022–2024**.
- **No browsing:** All values come from the CSV; no external sources.
- **Earliest FY YoY:** Prior-year comparisons may be unavailable for the first year.
- **AI optional:** With AI OFF, phrasing should roughly match the predefined intents.
- **Strict FAQ:** Requires **exact** phrasing for those specific examples.

---

## 🔒 Security

- Never commit real keys. Use `.env` locally and keep only `.env.example` in the repo.
- The chatbot never fetches external data at runtime; optional AI calls are limited to NLU/summarization with facts provided by the engine.

---

## 📦 Submission (if packaging for review)

Include:
- Code (`chatbot/`, runners, UIs),  
- `data/financials_phase1.csv`,  
- `README.md`, `requirements.txt`, `.env.example`,  
- Optional `out/qa_report.csv` or a small transcript of test Q→A.

Exclude:
- `.venv/`, `__pycache__/`, `.ipynb_checkpoints/`, `out/` screenshots (optional), raw SEC HTMLs, **any secrets**.

---

## 📝 License

This project is licensed under the **MIT License**. See [LICENSE](./LICENSE) for details.

---

## 🙌 Acknowledgments

Built as part of the **BCG GenAI Job Simulation** to demonstrate a practical, explainable, and guard-railed approach to financial Q&A on top of SEC-derived data.
