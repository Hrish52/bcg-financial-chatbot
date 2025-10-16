def fmt_mm(x):
    try:
        if x is None: return "n/a"
        if isinstance(x, float) and x != x:  # NaN check
            return "n/a"
        return f"{x:,.0f}"
    except Exception:
        return "n/a"

TEMPLATES = {
    "total_revenue":      "{company} revenue in FY{year}: {revenue} USD mm.",
    "net_income_change":  "{company} net income in FY{year}: {ni} USD mm "
                          "({ni_yoy_abs:+,.0f} vs prior year, {ni_yoy_pct:+.2f}%).",
    "cfo_and_margin":     "{company} CFO in FY{year}: {cfo} USD mm (CFO margin {cfo_margin:.2f}%).",
    "assets_liabs_lev":   "{company} in FY{year}: Assets {assets} USD mm, Liabilities {liabs} USD mm "
                          "(Leverage {lev:.2f}).",
    "revenue_trend":      "{company} revenue trend (FY{y0}→FY{y2}): {r0} → {r1} → {r2} USD mm.",
    "not_found":          "I couldn’t find data for {company} in FY{year}. Valid years: {years}.",
    "bad_year":           "FY{year} isn’t available for {company}. Try one of: {years}.",
}

TEMPLATES.update({
    "summary_header":   "**{company} — FY{year}**",
    "summary_line1":    "- Revenue {rev} USD mm; Net income {ni} USD mm; CFO {cfo} USD mm.",
    "summary_line2":    "- YoY: Revenue {rev_yoy}; Net income {ni_yoy}.",
    "summary_line3":    "- CFO margin {cfo_margin}%; Leverage {lev}.",
    "summary_line4":    "- 3-year revenue: {r0} → {r1} → {r2} USD mm.",
})
