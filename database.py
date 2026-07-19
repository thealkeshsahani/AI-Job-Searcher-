"""
database.py
-----------
Lightweight SQLite persistence layer for the Job Search AI Agent.

Stores:
    - saved_jobs         : jobs the user bookmarked / applied to
    - search_history      : past search queries (for quick re-run + analytics)
    - resume_scores       : historical ATS scores for uploaded resumes
"""

import sqlite3
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "career_agent.db"
DB_PATH.parent.mkdir(exist_ok=True)


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Create tables if they do not already exist. Safe to call every run."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                company TEXT,
                location TEXT,
                salary_min REAL,
                salary_max REAL,
                url TEXT,
                description TEXT,
                status TEXT DEFAULT 'saved',   -- saved | applied | interviewing | rejected | offer
                notice_period TEXT,
                created_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS search_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT,
                location TEXT,
                min_salary_lpa REAL,
                results_count INTEGER,
                created_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS resume_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT,
                ats_score REAL,
                matched_keywords TEXT,
                missing_keywords TEXT,
                created_at TEXT
            )
            """
        )


def save_job(job: dict, status: str = "saved"):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO saved_jobs
                (title, company, location, salary_min, salary_max, url, description, status, notice_period, created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (
                job.get("title"),
                job.get("company"),
                job.get("location"),
                job.get("salary_min"),
                job.get("salary_max"),
                job.get("url"),
                job.get("description", "")[:2000],
                status,
                job.get("notice_period"),
                datetime.utcnow().isoformat(),
            ),
        )


def list_saved_jobs():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM saved_jobs ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def update_job_status(job_id: int, status: str):
    with get_connection() as conn:
        conn.execute("UPDATE saved_jobs SET status=? WHERE id=?", (status, job_id))


def delete_job(job_id: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM saved_jobs WHERE id=?", (job_id,))


def log_search(keyword: str, location: str, min_salary_lpa: float, results_count: int):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO search_history (keyword, location, min_salary_lpa, results_count, created_at)
            VALUES (?,?,?,?,?)
            """,
            (keyword, location, min_salary_lpa, results_count, datetime.utcnow().isoformat()),
        )


def get_search_history(limit: int = 20):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM search_history ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


def log_resume_score(filename: str, score: float, matched: list, missing: list):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO resume_scores (filename, ats_score, matched_keywords, missing_keywords, created_at)
            VALUES (?,?,?,?,?)
            """,
            (filename, score, ",".join(matched), ",".join(missing), datetime.utcnow().isoformat()),
        )


def get_resume_history(limit: int = 10):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM resume_scores ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
