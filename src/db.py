"""
Database layer for job tracking and application status management using SQLite.
"""

import sqlite3
import os
import json
from datetime import datetime
from typing import List, Dict, Optional, Any

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "jobs.db")


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initializes the database schema if it doesn't already exist."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT,
                job_url TEXT,
                site TEXT,
                job_type TEXT,
                date_posted TEXT,
                description TEXT,
                match_score REAL DEFAULT 0,
                match_analysis TEXT,
                status TEXT DEFAULT 'DISCOVERED', 
                tailored_resume_path TEXT,
                cover_letter_path TEXT,
                applied_at TEXT,
                notes TEXT,
                outreach_data TEXT,
                outreach_status TEXT DEFAULT 'PENDING',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_score ON jobs(match_score)")
        
        # Migration check for existing tables
        cursor.execute("PRAGMA table_info(jobs)")
        existing_cols = [row["name"] for row in cursor.fetchall()]
        if "outreach_data" not in existing_cols:
            cursor.execute("ALTER TABLE jobs ADD COLUMN outreach_data TEXT")
        if "outreach_status" not in existing_cols:
            cursor.execute("ALTER TABLE jobs ADD COLUMN outreach_status TEXT DEFAULT 'PENDING'")
        conn.commit()


def save_jobs(jobs: List[Dict[str, Any]]) -> int:
    """
    Saves a batch of discovered jobs into the database.
    Ignores duplicates based on unique job_id or url.
    Returns the number of new jobs inserted.
    """
    init_db()
    inserted_count = 0
    with get_db_connection() as conn:
        cursor = conn.cursor()
        for job in jobs:
            job_id = job.get("job_id") or job.get("job_url") or f"{job.get('title')}_{job.get('company')}"
            try:
                cursor.execute("""
                    INSERT OR IGNORE INTO jobs 
                    (job_id, title, company, location, job_url, site, job_type, date_posted, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    str(job_id),
                    job.get("title", "Unknown Title"),
                    job.get("company", "Unknown Company"),
                    job.get("location", ""),
                    job.get("job_url", ""),
                    job.get("site", ""),
                    job.get("job_type", ""),
                    str(job.get("date_posted", "")),
                    job.get("description", "")
                ))
                if cursor.rowcount > 0:
                    inserted_count += 1
            except Exception as e:
                print(f"Error saving job {job_id}: {e}")
        conn.commit()
    return inserted_count


def get_unscored_jobs(limit: int = 50) -> List[Dict[str, Any]]:
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM jobs 
            WHERE status = 'DISCOVERED' AND (match_score = 0 OR match_score IS NULL)
            ORDER BY id DESC LIMIT ?
        """, (limit,))
        return [dict(row) for row in cursor.fetchall()]


def update_job_score(job_id: str, score: float, analysis: Dict[str, Any]):
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE jobs 
            SET match_score = ?, match_analysis = ?, status = 'SCORED'
            WHERE job_id = ?
        """, (score, json.dumps(analysis), job_id))
        conn.commit()


def get_actionable_jobs(min_score: float = 70.0) -> List[Dict[str, Any]]:
    """Returns jobs scored above the threshold that are ready to tailor or apply."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM jobs 
            WHERE match_score >= ? AND status IN ('SCORED', 'TAILORED')
            ORDER BY match_score DESC, id DESC
        """, (min_score,))
        return [dict(row) for row in cursor.fetchall()]


def update_job_tailored(job_id: str, resume_path: str, cover_letter_path: str):
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE jobs 
            SET tailored_resume_path = ?, cover_letter_path = ?, status = 'TAILORED'
            WHERE job_id = ?
        """, (resume_path, cover_letter_path, job_id))
        conn.commit()


def update_job_outreach(job_id: str, outreach_data: Dict[str, Any]):
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE jobs 
            SET outreach_data = ?
            WHERE job_id = ?
        """, (json.dumps(outreach_data), job_id))
        conn.commit()


def mark_outreach_sent(job_id: str, channel: str = "linkedin", notes: str = ""):
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE jobs 
            SET outreach_status = 'SENT', notes = coalesce(notes || ' | ', '') || ?
            WHERE job_id = ?
        """, (f"Outreach sent via {channel}: {notes}", job_id))
        conn.commit()


def mark_job_applied(job_id: str, notes: str = ""):
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        cursor.execute("""
            UPDATE jobs 
            SET status = 'APPLIED', applied_at = ?, notes = ?
            WHERE job_id = ?
        """, (now, notes, job_id))
        conn.commit()


def mark_job_skipped(job_id: str, reason: str = ""):
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE jobs 
            SET status = 'SKIPPED', notes = ?
            WHERE job_id = ?
        """, (reason, job_id))
        conn.commit()


def get_all_jobs(status: Optional[str] = None) -> List[Dict[str, Any]]:
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if status:
            cursor.execute("SELECT * FROM jobs WHERE status = ? ORDER BY match_score DESC, id DESC", (status,))
        else:
            cursor.execute("SELECT * FROM jobs ORDER BY match_score DESC, id DESC")
        return [dict(row) for row in cursor.fetchall()]
