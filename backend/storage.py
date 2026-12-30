"""SQLite persistence for sessions, audit trail, and service-readiness case files."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.pii import mask_pii


class Storage:
    """Lightweight SQLite storage with automatic PII masking on audit logs."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    state TEXT NOT NULL,
                    language TEXT DEFAULT 'en',
                    facts_json TEXT DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_trail (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS case_files (
                    case_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    case_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def upsert_session(
        self,
        session_id: str,
        state: str,
        language: str = "en",
        facts: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Create or update a session record."""
        now = self._now()
        facts_str = mask_pii(json.dumps(facts or {}, ensure_ascii=False))
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (session_id, state, language, facts_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    state = excluded.state,
                    language = excluded.language,
                    facts_json = excluded.facts_json,
                    updated_at = excluded.updated_at
                """,
                (session_id, state, language, facts_str, now, now),
            )

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a session by ID."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
            ).fetchone()
            if not row:
                return None
            return {
                "session_id": row["session_id"],
                "state": row["state"],
                "language": row["language"],
                "facts": json.loads(row["facts_json"]),
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }

    def log_audit(
        self, session_id: str, event_type: str, payload: Dict[str, Any]
    ) -> None:
        """Log an audit event with PII masked."""
        masked_payload = mask_pii(json.dumps(payload, ensure_ascii=False))
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_trail (session_id, event_type, payload_json, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (session_id, event_type, masked_payload, self._now()),
            )

    def get_audit_trail(self, session_id: str) -> List[Dict[str, Any]]:
        """Return all audit events for a session in chronological order."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_trail WHERE session_id = ? ORDER BY id ASC",
                (session_id,),
            ).fetchall()
            return [
                {
                    "id": r["id"],
                    "session_id": r["session_id"],
                    "event_type": r["event_type"],
                    "payload": json.loads(r["payload_json"]),
                    "created_at": r["created_at"],
                }
                for r in rows
            ]
