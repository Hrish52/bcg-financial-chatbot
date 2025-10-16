from pathlib import Path
from tabulate import tabulate
from chatbot.loader import load_financials, latest_fy_per_ticker

CSV = Path("data/financials_phase1.csv")

def main():
    df = load_financials(CSV)
    print(f"Rows: {len(df)}, Companies: {df['Ticker'].nunique()}, Years: {df['FiscalYear'].min()}–{df['FiscalYear'].max()}")
    latest = latest_fy_per_ticker(df)
    cols = ["Company","Ticker","FiscalYear","FiscalPeriodEnd","TotalRevenue","NetIncome","CashFromOperations"]
    print("\nLatest FY per company (USD millions):")
    print(tabulate(latest[cols], headers="keys", tablefmt="github", floatfmt=",.1f"))

    core = ["TotalRevenue","NetIncome","CashFromOperations","TotalAssets","TotalLiabilities"]
    if latest[core].isna().any().any():
        print("\n⚠️  Some latest-year metrics are missing. Check the CSV/QA report.")
    else:
        print("\n✅ Latest-year rows look complete for core metrics.")

if __name__ == "__main__":
    main()
