from pathlib import Path
import pandas as pd
from typing import Dict, Any 

def load_financials(csv_path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    expected_columns = {
        "Company","Ticker","FiscalYear","FiscalPeriodEnd",
        "TotalRevenue","NetIncome","CashFromOperations","TotalAssets","TotalLiabilities"
    }
    missing_columns = [c for c in expected_columns if c not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing columns in: {missing_columns}")
    
    df['FiscalYear'] = pd.to_numeric(df['FiscalYear'], errors='coerce').astype('Int64')
    for c in ["TotalRevenue","NetIncome","CashFromOperations","TotalAssets","TotalLiabilities"]:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    return df

def latest_fy_per_ticker(df: pd.DataFrame) -> pd.DataFrame:
    # Defensive checks
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"latest_fy_per_ticker expected a pandas DataFrame, got {type(df).__name__}")
    for col in ("Ticker", "FiscalYear", "Company"):
        if col not in df.columns:
            raise ValueError(f"Missing required column: {col}")

    # Sort by ticker + fiscal year (ascending), then take the last row per ticker = latest FY
    df_sorted = df.sort_values(["Ticker", "FiscalYear"])
    latest = (
        df_sorted
        .groupby("Ticker", as_index=False, sort=False)
        .tail(1)                         # last row within each ticker group
        .sort_values("Company")
        .reset_index(drop=True)
    )
    return latest

def prepare_kb(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Build a tiny in-memory KB for fast rule-based lookup.
    Keys:
      - by_key[(ticker, year)] -> dict of values
      - latest_year[ticker]    -> int
      - valid_years[ticker]    -> sorted list
      - last3_years[ticker]    -> 3 most recent fiscal years (ascending)
    """
    # normalize
    metrics = ["TotalRevenue","NetIncome","CashFromOperations","TotalAssets","TotalLiabilities"]
    df = df.copy()
    for c in metrics:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["FiscalYear"] = pd.to_numeric(df["FiscalYear"], errors="coerce").astype("Int64")

    # compute margins if missing
    if "CFOMargin_%" not in df.columns:
        df["CFOMargin_%"] = (df["CashFromOperations"] / df["TotalRevenue"] * 100).round(2)
    if "Leverage" not in df.columns:
        df["Leverage"] = (df["TotalLiabilities"] / df["TotalAssets"]).round(3)

    # YoY for NI (for convenience)
    df = df.sort_values(["Ticker","FiscalYear"])
    df["NetIncome_YoY_%"] = df.groupby("Ticker")["NetIncome"].pct_change().mul(100).round(2)
    df["NetIncome_YoY_Abs"] = df.groupby("Ticker")["NetIncome"].diff().round(1)

    # maps
    latest = (df.sort_values(["Ticker","FiscalYear"], ascending=[True, False])
                .groupby("Ticker").head(1)
                .set_index("Ticker")["FiscalYear"].astype(int).to_dict())

    valid_years = {t: sorted(g["FiscalYear"].dropna().astype(int).unique().tolist())
                   for t, g in df.groupby("Ticker")}

    last3_years = {t: sorted(g["FiscalYear"].dropna().astype(int).unique().tolist()[-3:])
                   for t, g in df.groupby("Ticker")}

    by_key = {}
    for _, r in df.iterrows():
        k = (str(r["Ticker"]), int(r["FiscalYear"]))
        by_key[k] = {
            "Company": r.get("Company"),
            "Revenue": r.get("TotalRevenue"),
            "NetIncome": r.get("NetIncome"),
            "NetIncome_YoY_%": r.get("NetIncome_YoY_%"),
            "NetIncome_YoY_Abs": r.get("NetIncome_YoY_Abs"),
            "CFO": r.get("CashFromOperations"),
            "CFOMargin_%": r.get("CFOMargin_%"),
            "Assets": r.get("TotalAssets"),
            "Liabilities": r.get("TotalLiabilities"),
            "Leverage": r.get("Leverage"),
            "PeriodEnd": r.get("FiscalPeriodEnd"),
        }

    return {
        "by_key": by_key,
        "latest_year": latest,
        "valid_years": valid_years,
        "last3_years": last3_years,
    }