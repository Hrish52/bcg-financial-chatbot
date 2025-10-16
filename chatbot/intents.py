# chatbot/intents.py
INTENTS = [
    {
        "id": "total_revenue",
        "examples": [
            "what is {company} revenue", "total revenue",
            "{company} revenue fy{year}", "revenue fy{year}"
        ],
        "needs": {"company": True, "year": False}
    },
    {
        "id": "net_income_change_yoy",
        "examples": [
            "how did net income change", "net income change",
            "{company} net income fy{year} change", "{company} net income change"
        ],
        "needs": {"company": True, "year": False}
    },
    {
        "id": "cfo_and_margin",
        "examples": [
            "cfo", "operating cash flow", "cash from operations",
            "{company} cfo fy{year}", "cfo margin"
        ],
        "needs": {"company": True, "year": False}
    },
    {
        "id": "assets_liabilities_leverage",
        "examples": [
            "assets and liabilities", "leverage", "balance sheet",
            "{company} assets fy{year}", "{company} liabilities fy{year}"
        ],
        "needs": {"company": True, "year": False}
    },
    {
        "id": "revenue_trend_summary",
        "examples": [
            "revenue trend", "revenue summary", "3 year revenue",
            "{company} revenue trend"
        ],
        "needs": {"company": True, "year": False}
    },
    {
    "id": "company_summary",
    "examples": [
        "summary", "summarize", "insights", "overview",
        "{company} summary", "summarize {company}",
        "{company} insights", "{company} overview",
        "{company} summary fy{year}"
    ],
    "needs": {"company": True, "year": False}
    }
]
