"""
job_search.py
-------------
Wraps the Adzuna Jobs API (https://developer.adzuna.com/) which:
  - has a genuinely free developer tier (no credit card required)
  - has first-class coverage of the Indian job market (country code "in")
  - returns salary, location, description, and a direct apply URL

Naukri / LinkedIn / Monster do not expose public job-search APIs, so Adzuna
is used as the "primary" live data source. The module is written so that a
different provider can be swapped in later by implementing `.search()` with
the same return shape (see `_normalise_job`).

If no Adzuna credentials are configured, `search_jobs()` transparently falls
back to a small bundled sample dataset (data/sample_jobs.json) so the app is
still demoable without any API keys.
"""

import os
import json
import requests
from pathlib import Path
from functools import lru_cache

ADZUNA_BASE_URL = "https://api.adzuna.com/v1/api/jobs"

METRO_CITIES = {"mumbai", "delhi", "bangalore", "bengaluru", "pune", "hyderabad",
                 "chennai", "kolkata", "gurugram", "gurgaon", "noida"}

SAMPLE_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_jobs.json"


def _get_credentials():
    return os.getenv("ADZUNA_APP_ID"), os.getenv("ADZUNA_APP_KEY")


def _classify_location(location: str) -> str:
    if not location:
        return "Unknown"
    loc = location.lower()
    for city in METRO_CITIES:
        if city in loc:
            return "Metro"
    return "Tier-2/Other"


def _usd_to_lpa(annual_amount, currency_hint="INR"):
    """Adzuna India already returns amounts in INR. Convert annual INR -> LPA."""
    if annual_amount is None:
        return None
    return round(annual_amount / 100000, 2)


def _guess_notice_period(description: str) -> str:
    if not description:
        return "Not specified"
    text = description.lower()
    for days in ["90 days", "60 days", "45 days", "30 days", "15 days", "immediate"]:
        if days in text:
            return days.title()
    return "Not specified"


def _normalise_job(raw: dict) -> dict:
    """Convert an Adzuna API job record into our internal standard shape."""
    salary_min = raw.get("salary_min")
    salary_max = raw.get("salary_max")
    location = raw.get("location", {}).get("display_name", "")
    description = raw.get("description", "")

    return {
        "title": raw.get("title", "Untitled role"),
        "company": (raw.get("company") or {}).get("display_name", "Unknown"),
        "location": location,
        "location_type": _classify_location(location),
        "salary_min": salary_min,
        "salary_max": salary_max,
        "salary_min_lpa": _usd_to_lpa(salary_min),
        "salary_max_lpa": _usd_to_lpa(salary_max),
        "description": description,
        "url": raw.get("redirect_url", ""),
        "created": raw.get("created", ""),
        "notice_period": _guess_notice_period(description),
        "category": (raw.get("category") or {}).get("label", ""),
    }


def _load_sample_jobs():
    if SAMPLE_DATA_PATH.exists():
        with open(SAMPLE_DATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def search_jobs(
    keyword: str,
    location: str = "India",
    min_salary_lpa: float = 0,
    max_results: int = 20,
    work_from_home: bool = False,
    country: str = None,
):
    """
    Search live jobs via Adzuna. Falls back to bundled sample data if
    ADZUNA_APP_ID / ADZUNA_APP_KEY are not configured or the API call fails.

    Returns: list[dict] using the normalised job shape from `_normalise_job`.
    """
    app_id, app_key = _get_credentials()
    country = country or os.getenv("ADZUNA_COUNTRY", "in")

    if not app_id or not app_key:
        return _search_sample(keyword, location, min_salary_lpa, work_from_home, max_results)

    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": max_results,
        "what": keyword,
        "where": location if location and location.lower() != "india" else "",
        "content-type": "application/json",
    }
    if min_salary_lpa:
        params["salary_min"] = int(min_salary_lpa * 100000)
    if work_from_home:
        params["what_phrase"] = f"{keyword} remote"

    url = f"{ADZUNA_BASE_URL}/{country}/search/1"

    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        payload = resp.json()
        jobs = [_normalise_job(r) for r in payload.get("results", [])]
        if not jobs:
            # API reachable but zero hits -> still show something useful
            return _search_sample(keyword, location, min_salary_lpa, work_from_home, max_results)
        return jobs
    except requests.RequestException:
        # Network / auth failure -> graceful fallback, never crash the UI
        return _search_sample(keyword, location, min_salary_lpa, work_from_home, max_results)


def _search_sample(keyword, location, min_salary_lpa, work_from_home, max_results):
    jobs = [_normalise_job_from_sample(j) for j in _load_sample_jobs()]

    kw = (keyword or "").lower()
    loc = (location or "").lower()

    def matches(j):
        text = f"{j['title']} {j['company']} {j['description']}".lower()
        if kw and kw not in text:
            return False
        if loc and loc not in "india" and loc not in j["location"].lower():
            return False
        if min_salary_lpa and (j["salary_min_lpa"] or 0) < min_salary_lpa:
            return False
        if work_from_home and "remote" not in j["location"].lower() and "wfh" not in j["description"].lower():
            return False
        return True

    return [j for j in jobs if matches(j)][:max_results]


def _normalise_job_from_sample(raw: dict) -> dict:
    # Sample jobs are already stored close to normalised shape.
    raw = dict(raw)
    raw.setdefault("location_type", _classify_location(raw.get("location", "")))
    raw.setdefault("notice_period", _guess_notice_period(raw.get("description", "")))
    raw.setdefault("salary_min_lpa", _usd_to_lpa(raw.get("salary_min")))
    raw.setdefault("salary_max_lpa", _usd_to_lpa(raw.get("salary_max")))
    return raw


def format_salary_range(job: dict) -> str:
    lo, hi = job.get("salary_min_lpa"), job.get("salary_max_lpa")
    if lo and hi:
        return f"₹{lo} - ₹{hi} LPA"
    if lo:
        return f"₹{lo}+ LPA"
    return "Not disclosed"
