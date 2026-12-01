"""SQLite-backed implementation of the SessionManager interface."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
from uuid import uuid4

from src.game_models import GameSession, create_game_session, validate_game_state
from src.state_manager import SessionNotFoundError
from src.world_loader import WorldConfig


class SQLiteSessionManager:
    """Persist validated game sessions using atomic SQLite transactions."""

    def __init__(self, database_path: str | Path, world: WorldConfig):
        self.database_path = str(database_path)
        self.world = world
        self._lock = RLock()
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    state_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )

    def _connect(self):
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    @contextmanager
    def _connection(self):
        """Commit on success, roll back on failure, and always close."""
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def create_session(self) -> GameSession:
        session = create_game_session(self.world, str(uuid4()))
        with self._lock, self._connection() as connection:
            connection.execute(
                "INSERT INTO sessions(session_id, state_json) VALUES (?, ?)",
                (session.session_id, session.model_dump_json()),
            )
        return session.model_copy(deep=True)

    def get_session(self, session_id: str) -> GameSession:
        with self._lock, self._connection() as connection:
            row = connection.execute(
                "SELECT state_json FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        if row is None:
            raise SessionNotFoundError(
                f"Session '{session_id}' was not found."
            )
        session = GameSession.model_validate_json(row["state_json"])
        validate_game_state(session, self.world)
        return session

    def save_session(self, session: GameSession) -> GameSession:
        validated = GameSession.model_validate(session.model_dump())
        validate_game_state(validated, self.world)
        with self._lock, self._connection() as connection:
            cursor = connection.execute(
                """UPDATE sessions
                   SET state_json = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE session_id = ?""",
                (validated.model_dump_json(), validated.session_id),
            )
            if cursor.rowcount != 1:
                raise SessionNotFoundError(
                    f"Session '{validated.session_id}' was not found."
                )
        return validated.model_copy(deep=True)

    def reset_session(self, session_id: str) -> GameSession:
        reset = create_game_session(self.world, session_id)
        return self.save_session(reset)

    def delete_session(self, session_id: str) -> None:
        with self._lock, self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM sessions WHERE session_id = ?", (session_id,)
            )
            if cursor.rowcount != 1:
                raise SessionNotFoundError(
                    f"Session '{session_id}' was not found."
                )

    def list_session_ids(self) -> list[str]:
        with self._lock, self._connection() as connection:
            rows = connection.execute(
                "SELECT session_id FROM sessions ORDER BY updated_at DESC"
            ).fetchall()
        return [row["session_id"] for row in rows]
