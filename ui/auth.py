"""SQLite persistence, PBKDF2 authentication, and per-user Q&A history.

All user data is isolated by ``user_id``. Every query is parameterized and every
question/history mutation includes the owner predicate ``user_id = ?``.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

PBKDF2_ITERATIONS = 200_000
SALT_BYTES = 16
MIN_PASSWORD_LENGTH = 6

EMAIL_RE = re.compile(
    r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$"
)
SAFE_USER_ID_RE = re.compile(r"^[0-9a-fA-F\-]{36}$")


class AuthError(Exception):
    """A user-facing authentication or validation error."""


def _data_dir() -> Path:
    return Path(os.getenv("RESEARCHIQ_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))


def db_path() -> Path:
    return _data_dir() / "researchiq.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db() -> None:
    """Create the schema and indexes if they do not exist yet."""
    with _connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                sources_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_questions_user_created
            ON questions (user_id, created_at DESC, id DESC);
            """
        )


def hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    """Return ``(digest_hex, salt_hex)`` using PBKDF2-HMAC-SHA256."""
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return digest.hex(), salt.hex()


def verify_password(password: str, password_hash: str, password_salt: str) -> bool:
    try:
        candidate, _ = hash_password(password, password_salt)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate, password_hash)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def validate_email(email: str) -> str:
    normalized = normalize_email(email)
    if not normalized or len(normalized) > 254 or not EMAIL_RE.match(normalized):
        raise AuthError("Enter a valid email address (for example name@university.edu).")
    return normalized


def validate_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise AuthError(
            f"Password must contain at least {MIN_PASSWORD_LENGTH} characters."
        )


def _row_to_user(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "created_at": row["created_at"],
    }


def user_dir(user_id: str) -> Path:
    if not SAFE_USER_ID_RE.match(user_id or ""):
        raise AuthError("Invalid user identifier.")
    return _data_dir() / "users" / user_id


def papers_dir(user_id: str) -> Path:
    return user_dir(user_id) / "papers"


def ensure_user_dirs(user_id: str) -> Path:
    papers = papers_dir(user_id)
    papers.mkdir(parents=True, exist_ok=True)
    return papers


def create_user(name: str, email: str, password: str) -> dict[str, Any]:
    """Register a new account and create its private workspace."""
    clean_name = (name or "").strip()
    if not clean_name:
        raise AuthError("Enter your full name.")
    if len(clean_name) > 120:
        raise AuthError("Name is too long (maximum 120 characters).")

    clean_email = validate_email(email)
    validate_password(password)

    password_hash, password_salt = hash_password(password)
    user_id = str(uuid.uuid4())
    created_at = _utc_now()

    ensure_user_dirs(user_id)
    try:
        with _connect() as connection:
            connection.execute(
                "INSERT INTO users (id, name, email, password_hash, password_salt, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, clean_name, clean_email, password_hash, password_salt, created_at),
            )
    except sqlite3.IntegrityError as exc:
        raise AuthError("An account with this email already exists.") from exc

    return {
        "id": user_id,
        "name": clean_name,
        "email": clean_email,
        "created_at": created_at,
    }


def authenticate(email: str, password: str) -> dict[str, Any] | None:
    clean_email = normalize_email(email or "")
    if not clean_email or not password:
        return None
    with _connect() as connection:
        row = connection.execute(
            "SELECT id, name, email, password_hash, password_salt, created_at "
            "FROM users WHERE email = ?",
            (clean_email,),
        ).fetchone()
    if row is None:
        return None
    if not verify_password(password, row["password_hash"], row["password_salt"]):
        return None
    return _row_to_user(row)


def get_user(user_id: str) -> dict[str, Any] | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT id, name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return _row_to_user(row) if row else None


def user_exists(email: str) -> bool:
    with _connect() as connection:
        row = connection.execute(
            "SELECT 1 FROM users WHERE email = ?", (normalize_email(email),)
        ).fetchone()
    return row is not None


def save_question(
    user_id: str,
    question: str,
    answer: str,
    sources: Iterable[dict[str, Any]] | None = None,
) -> int:
    clean_question = (question or "").strip()
    if not clean_question:
        raise AuthError("Question cannot be empty.")
    if not get_user(user_id):
        raise AuthError("Your session is no longer valid. Please log in again.")
    payload = json.dumps(list(sources or []), ensure_ascii=False)
    with _connect() as connection:
        cursor = connection.execute(
            "INSERT INTO questions (user_id, question, answer, sources_json, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, clean_question, answer, payload, _utc_now()),
        )
        return int(cursor.lastrowid)


def list_questions(
    user_id: str, search: str = "", limit: int | None = None
) -> list[dict[str, Any]]:
    search = (search or "").strip()
    sql = "SELECT id, user_id, question, answer, sources_json, created_at FROM questions WHERE user_id = ?"
    params: list[Any] = [user_id]
    if search:
        sql += " AND (question LIKE ? OR answer LIKE ?)"
        like = f"%{search}%"
        params.extend([like, like])
    sql += " ORDER BY created_at DESC, id DESC"
    if limit is not None:
        sql += " LIMIT ?"
        params.append(int(limit))

    rows: list[dict[str, Any]] = []
    with _connect() as connection:
        for row in connection.execute(sql, params).fetchall():
            try:
                sources = json.loads(row["sources_json"] or "[]")
            except json.JSONDecodeError:
                sources = []
            rows.append(
                {
                    "id": int(row["id"]),
                    "question": row["question"],
                    "answer": row["answer"],
                    "sources": sources,
                    "created_at": row["created_at"],
                }
            )
    return rows


def count_questions(user_id: str) -> int:
    with _connect() as connection:
        row = connection.execute(
            "SELECT COUNT(*) AS total FROM questions WHERE user_id = ?", (user_id,)
        ).fetchone()
    return int(row["total"]) if row else 0


def delete_question(user_id: str, question_id: int) -> bool:
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM questions WHERE id = ? AND user_id = ?",
            (int(question_id), user_id),
        )
        return cursor.rowcount > 0


def clear_questions(user_id: str) -> int:
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM questions WHERE user_id = ?", (user_id,)
        )
        return cursor.rowcount


def delete_user(user_id: str) -> None:
    """Remove the account, its history, and its private workspace."""
    with _connect() as connection:
        connection.execute("DELETE FROM users WHERE id = ?", (user_id,))
    import shutil

    shutil.rmtree(user_dir(user_id), ignore_errors=True)