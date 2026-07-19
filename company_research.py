"""
company_research.py
--------------------
Provides quick company insights for job seekers.

Glassdoor / AmbitionBox / Crunchbase do not offer free public APIs, so this
module uses:
  1. Wikipedia's free, keyless API for a factual company overview.
  2. A small curated dataset (COMPANY_INSIGHTS) with culture / benefits
     notes for well-known Indian employers, to demonstrate the "India-focused
     company intelligence" feature end-to-end without paid API access.

Swap in a paid provider later by replacing `get_company_overview()`'s
Wikipedia call with the relevant SDK request — the return shape stays same.
"""

import wikipedia

wikipedia.set_lang("en")

# A tiny curated seed dataset — extend this as needed for your demo.
COMPANY_INSIGHTS = {
    "tcs": {
        "culture": "Structured, process-driven, strong emphasis on training (ILP) for freshers.",
        "notice_period": "60-90 days typical",
        "wfh_policy": "Hybrid, 3 days office (varies by project)",
        "avg_rating": 3.8,
    },
    "infosys": {
        "culture": "Learning-focused with a well-known internal training campus (Mysore).",
        "notice_period": "60 days typical",
        "wfh_policy": "Hybrid, varies by project",
        "avg_rating": 3.7,
    },
    "wipro": {
        "culture": "Diverse project portfolio, strong in enterprise consulting.",
        "notice_period": "60-90 days typical",
        "wfh_policy": "Hybrid",
        "avg_rating": 3.6,
    },
    "flipkart": {
        "culture": "Fast-paced, e-commerce/product environment, performance-driven.",
        "notice_period": "30-60 days typical",
        "wfh_policy": "Hybrid, 3 days office",
        "avg_rating": 3.9,
    },
    "zomato": {
        "culture": "Startup-like pace, flat hierarchy, high ownership expected.",
        "notice_period": "30 days typical",
        "wfh_policy": "Flexible / remote-friendly for many roles",
        "avg_rating": 3.8,
    },
    "swiggy": {
        "culture": "Product & ops heavy, fast iteration cycles.",
        "notice_period": "30-45 days typical",
        "wfh_policy": "Hybrid",
        "avg_rating": 3.7,
    },
}


def _match_curated(company_name: str):
    key = company_name.strip().lower()
    for name, data in COMPANY_INSIGHTS.items():
        if name in key or key in name:
            return data
    return None


def get_company_overview(company_name: str) -> dict:
    """
    Returns a dict:
        {
          name, summary, url, culture, notice_period, wfh_policy,
          avg_rating, source
        }
    Gracefully degrades if Wikipedia has no matching page.
    """
    result = {
        "name": company_name,
        "summary": None,
        "url": None,
        "culture": None,
        "notice_period": None,
        "wfh_policy": None,
        "avg_rating": None,
        "source": "none",
    }

    # 1. Curated Indian HR-tech style insights, if we have them
    curated = _match_curated(company_name)
    if curated:
        result.update(curated)
        result["source"] = "curated"

    # 2. Wikipedia factual summary (best-effort, never raises)
    try:
        query = f"{company_name} company"
        page_title = wikipedia.search(query, results=1)
        if page_title:
            page = wikipedia.page(page_title[0], auto_suggest=False)
            result["summary"] = wikipedia.summary(page_title[0], sentences=3, auto_suggest=False)
            result["url"] = page.url
            if result["source"] == "none":
                result["source"] = "wikipedia"
    except Exception:
        # DisambiguationError / PageError / network issues -> just skip
        pass

    if result["summary"] is None and result["source"] == "none":
        result["summary"] = (
            f"No detailed public information found for '{company_name}'. "
            "Try checking the company's official careers page or LinkedIn."
        )

    return result
