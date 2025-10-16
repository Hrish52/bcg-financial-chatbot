from pathlib import Path
from chatbot.loader import load_financials, prepare_kb

CSV = Path("data/financials_phase1.csv")

df = load_financials(CSV)
kb = prepare_kb(df)

print("Tickers:", sorted(kb["valid_years"].keys()))
for t in sorted(kb["valid_years"]):
    print(f"{t}: years={kb['valid_years'][t]}, latest={kb['latest_year'][t]}, last3={kb['last3_years'][t]}")
