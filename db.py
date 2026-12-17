import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


DATABASE_PATH = Path(__file__).with_name("game_master.db")


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection(database_path: str | Path = DATABASE_PATH) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_session(
    title: str = "New adventure",
    database_path: str | Path = DATABASE_PATH,
) -> int:
    connection = get_connection(database_path)
    timestamp = _utc_timestamp()
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO sessions (title, created_at, updated_at)
                VALUES (?, ?, ?)
                """,
                (title, timestamp, timestamp),
            )
            session_id = cursor.lastrowid
            if session_id is None:
                raise sqlite3.DatabaseError("Could not create session.")
            return session_id
    finally:
        connection.close()


def list_sessions(
    database_path: str | Path = DATABASE_PATH,
) -> list[sqlite3.Row]:
    connection = get_connection(database_path)
    connection.row_factory = sqlite3.Row
    try:
        return connection.execute(
            """
            SELECT id, title, created_at, updated_at
            FROM sessions
            ORDER BY updated_at DESC, id DESC
            """
        ).fetchall()
    finally:
        connection.close()


def save_message(
    session_id: int,
    role: str,
    content: str,
    database_path: str | Path = DATABASE_PATH,
) -> int:
    if role not in ("user", "assistant"):
        raise ValueError("Role must be 'user' or 'assistant'.")

    connection = get_connection(database_path)
    timestamp = _utc_timestamp()
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO messages (session_id, role, content, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (session_id, role, content, timestamp),
            )
            connection.execute(
                "UPDATE sessions SET updated_at = ? WHERE id = ?",
                (timestamp, session_id),
            )
            message_id = cursor.lastrowid
            if message_id is None:
                raise sqlite3.DatabaseError("Could not save message.")
            return message_id
    finally:
        connection.close()


def load_messages(
    session_id: int,
    database_path: str | Path = DATABASE_PATH,
) -> list[sqlite3.Row]:
    connection = get_connection(database_path)
    connection.row_factory = sqlite3.Row
    try:
        return connection.execute(
            """
            SELECT id, session_id, role, content, created_at
            FROM messages
            WHERE session_id = ?
            ORDER BY created_at, id
            """,
            (session_id,),
        ).fetchall()
    finally:
        connection.close()


def save_adventure(
    session_id: int,
    adventure: dict[str, object],
    database_path: str | Path = DATABASE_PATH,
) -> int:
    connection = get_connection(database_path)
    timestamp = _utc_timestamp()
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO adventures (
                    session_id,
                    title,
                    premise,
                    objectives_json,
                    clues_json,
                    challenges_json,
                    starting_state_json,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    adventure["title"],
                    adventure["premise"],
                    json.dumps(adventure["objectives"]),
                    json.dumps(adventure["clues"]),
                    json.dumps(adventure["challenges"]),
                    json.dumps(adventure["starting_state"]),
                    timestamp,
                    timestamp,
                ),
            )
            connection.execute(
                "UPDATE sessions SET updated_at = ? WHERE id = ?",
                (timestamp, session_id),
            )
            adventure_id = cursor.lastrowid
            if adventure_id is None:
                raise sqlite3.DatabaseError("Could not save adventure.")
            return adventure_id
    finally:
        connection.close()


def initialize_database(database_path: str | Path = DATABASE_PATH) -> None:
    connection = get_connection(database_path)
    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL DEFAULT 'New adventure',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_messages_session_created
                ON messages (session_id, created_at, id);

            CREATE TABLE IF NOT EXISTS adventures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                premise TEXT NOT NULL,
                objectives_json TEXT NOT NULL,
                clues_json TEXT NOT NULL,
                challenges_json TEXT NOT NULL,
                starting_state_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
            );
            """
        )
    finally:
        connection.close()
