"""
Zero-Dependency SQLite Persistence Layer (`app/database.py`).

Uses Python's built-in `sqlite3` module to store:
1. `analysis_jobs`: Full history and results of `/predict/*` and `/analysis/*` runs.
2. `incident_reports`: Cryptographic deepfake incident takedown reports submitted from the UI.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.config import settings


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def _get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    target_path = db_path or settings.SQLITE_DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path), timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[Path] = None) -> None:
    """Create `analysis_jobs` and `incident_reports` tables if they do not exist."""
    with _get_connection(db_path) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT UNIQUE NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued',
                stage TEXT NOT NULL DEFAULT 'queued',
                progress INTEGER NOT NULL DEFAULT 0,
                media_type TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                job_dir TEXT NOT NULL,
                report_path TEXT,
                verdict TEXT,
                risk_score REAL,
                risk_level TEXT,
                confidence REAL,
                simulated INTEGER NOT NULL DEFAULT 1,
                result_json TEXT,
                stage2_json TEXT,
                error_message TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                completed_at TEXT
            );
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_analysis_jobs_job_id ON analysis_jobs(job_id);"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_analysis_jobs_created_at ON analysis_jobs(created_at DESC);"
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS incident_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT UNIQUE NOT NULL,
                submitted_at TEXT NOT NULL,
                file_name TEXT NOT NULL,
                media_type TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                fake_probability_percent INTEGER NOT NULL,
                source_platform TEXT NOT NULL,
                source_url TEXT NOT NULL,
                incident_category TEXT NOT NULL,
                urgency TEXT NOT NULL,
                reporter_email TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_incident_reports_created_at ON incident_reports(id DESC);"
        )
        conn.commit()


def _row_to_job_dict(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["simulated"] = bool(d.get("simulated", 1))
    for json_col in ("result_json", "stage2_json"):
        raw_val = d.get(json_col)
        if isinstance(raw_val, str) and raw_val:
            try:
                d[json_col] = json.loads(raw_val)
            except Exception:
                d[json_col] = None
        else:
            d[json_col] = None
    return d


def create_or_replace_job(
    job_id: str,
    media_type: str,
    original_filename: str,
    file_path: str,
    job_dir: str,
    simulated: bool = True,
    status: str = "queued",
    stage: str = "queued",
    progress: int = 0,
) -> Dict[str, Any]:
    """Insert or reset an analysis job record."""
    now = utc_now_iso()
    with _get_connection() as conn:
        conn.execute(
            """
            INSERT INTO analysis_jobs (
                job_id, status, stage, progress, media_type, original_filename,
                file_path, job_dir, simulated, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(job_id) DO UPDATE SET
                status = excluded.status,
                stage = excluded.stage,
                progress = excluded.progress,
                media_type = excluded.media_type,
                original_filename = excluded.original_filename,
                file_path = excluded.file_path,
                job_dir = excluded.job_dir,
                simulated = excluded.simulated,
                error_message = NULL,
                updated_at = excluded.updated_at
            """,
            (
                job_id,
                status,
                stage,
                progress,
                media_type,
                original_filename,
                file_path,
                job_dir,
                1 if simulated else 0,
                now,
                now,
            ),
        )
        conn.commit()
    return get_job(job_id) or {}


def update_job_progress(
    job_id: str,
    status: str,
    stage: str,
    progress: int,
    error_message: Optional[str] = None,
) -> None:
    """Update intermediate status and progress for `job_id`."""
    now = utc_now_iso()
    with _get_connection() as conn:
        if error_message is not None:
            conn.execute(
                """
                UPDATE analysis_jobs
                SET status = ?, stage = ?, progress = ?, error_message = ?, updated_at = ?
                WHERE job_id = ?
                """,
                (status, stage, progress, error_message, now, job_id),
            )
        else:
            conn.execute(
                """
                UPDATE analysis_jobs
                SET status = ?, stage = ?, progress = ?, updated_at = ?
                WHERE job_id = ?
                """,
                (status, stage, progress, now, job_id),
            )
        conn.commit()


def complete_job(
    job_id: str,
    verdict: str,
    risk_score: float,
    risk_level: str,
    confidence: float,
    simulated: bool,
    result_json: Dict[str, Any],
    stage2_json: Optional[Dict[str, Any]] = None,
) -> None:
    """Mark `job_id` as completed and store structured result JSON."""
    now = utc_now_iso()
    with _get_connection() as conn:
        conn.execute(
            """
            UPDATE analysis_jobs
            SET status = 'completed',
                stage = 'completed',
                progress = 100,
                verdict = ?,
                risk_score = ?,
                risk_level = ?,
                confidence = ?,
                simulated = ?,
                result_json = ?,
                stage2_json = ?,
                updated_at = ?,
                completed_at = ?
            WHERE job_id = ?
            """,
            (
                verdict,
                float(risk_score),
                risk_level,
                float(confidence),
                1 if simulated else 0,
                json.dumps(result_json),
                json.dumps(stage2_json) if stage2_json is not None else None,
                now,
                now,
                job_id,
            ),
        )
        conn.commit()


def set_job_report_path(job_id: str, report_path: str) -> None:
    """Record generated PDF report path for `job_id`."""
    now = utc_now_iso()
    with _get_connection() as conn:
        conn.execute(
            "UPDATE analysis_jobs SET report_path = ?, updated_at = ? WHERE job_id = ?",
            (report_path, now, job_id),
        )
        conn.commit()


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    """Fetch a single job by `job_id`."""
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM analysis_jobs WHERE job_id = ?", (job_id,)
        ).fetchone()
    if row is None:
        return None
    return _row_to_job_dict(row)


def list_jobs(limit: int = 20, offset: int = 0) -> Tuple[int, List[Dict[str, Any]]]:
    """Return `(total_count, jobs_list)` ordered newest first."""
    with _get_connection() as conn:
        total_row = conn.execute("SELECT COUNT(*) AS cnt FROM analysis_jobs").fetchone()
        total = int(total_row["cnt"]) if total_row else 0
        rows = conn.execute(
            "SELECT * FROM analysis_jobs ORDER BY id DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    return total, [_row_to_job_dict(r) for r in rows]


def delete_job(job_id: str) -> bool:
    """Delete a job record by `job_id`. Returns True if deleted."""
    with _get_connection() as conn:
        cur = conn.execute("DELETE FROM analysis_jobs WHERE job_id = ?", (job_id,))
        conn.commit()
        return cur.rowcount > 0


# =====================================================================
# Incident Report Persistence (`incident_reports`)
# =====================================================================
def _row_to_incident_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "incidentId": row["incident_id"],
        "submittedAt": row["submitted_at"],
        "fileName": row["file_name"],
        "mediaType": row["media_type"],
        "sha256": row["sha256"],
        "fakeProbabilityPercent": int(row["fake_probability_percent"]),
        "sourcePlatform": row["source_platform"],
        "sourceUrl": row["source_url"],
        "incidentCategory": row["incident_category"],
        "urgency": row["urgency"],
        "reporterEmail": row["reporter_email"],
        "description": row["description"],
        "status": row["status"],
    }


def save_incident_report(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Insert or update an IncidentReportSubmission record in SQLite."""
    now = utc_now_iso()
    incident_id = str(payload.get("incidentId") or f"INC-{int(datetime.now().timestamp())}")
    submitted_at = str(payload.get("submittedAt") or now)
    with _get_connection() as conn:
        conn.execute(
            """
            INSERT INTO incident_reports (
                incident_id, submitted_at, file_name, media_type, sha256,
                fake_probability_percent, source_platform, source_url,
                incident_category, urgency, reporter_email, description, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(incident_id) DO UPDATE SET
                submitted_at = excluded.submitted_at,
                file_name = excluded.file_name,
                media_type = excluded.media_type,
                sha256 = excluded.sha256,
                fake_probability_percent = excluded.fake_probability_percent,
                source_platform = excluded.source_platform,
                source_url = excluded.source_url,
                incident_category = excluded.incident_category,
                urgency = excluded.urgency,
                reporter_email = excluded.reporter_email,
                description = excluded.description,
                status = excluded.status
            """,
            (
                incident_id,
                submitted_at,
                str(payload.get("fileName", "")),
                str(payload.get("mediaType", "video")),
                str(payload.get("sha256", "")),
                int(payload.get("fakeProbabilityPercent", 50)),
                str(payload.get("sourcePlatform", "Other Web URL")),
                str(payload.get("sourceUrl", "")),
                str(payload.get("incidentCategory", "Identity Impersonation")),
                str(payload.get("urgency", "Standard")),
                str(payload.get("reporterEmail", "")),
                str(payload.get("description", "")),
                str(payload.get("status", "UNDER_REVIEW")),
                now,
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM incident_reports WHERE incident_id = ?", (incident_id,)
        ).fetchone()
    return _row_to_incident_dict(row) if row else payload


def list_incident_reports(limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    """Return incident reports ordered newest first."""
    with _get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM incident_reports ORDER BY id DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    return [_row_to_incident_dict(r) for r in rows]


def delete_incident_report(incident_id: str) -> bool:
    """Delete an incident report by `incident_id`."""
    with _get_connection() as conn:
        cur = conn.execute(
            "DELETE FROM incident_reports WHERE incident_id = ?", (incident_id,)
        )
        conn.commit()
        return cur.rowcount > 0
