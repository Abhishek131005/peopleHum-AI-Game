"""Manage the lifecycle of game sessions."""

from threading import RLock
from uuid import uuid4

from src.game_models import (
    GameSession,
    create_game_session,
    validate_game_state,
)
from src.world_loader import WorldConfig


class SessionNotFoundError(Exception):
    """Raised when a requested game session does not exist."""


class SessionManager:
    """
    Create, retrieve, save, reset and delete game sessions.

    This version uses in-memory storage. The public methods are
    designed so that persistent storage can be introduced later.
    """

    def __init__(self, world: WorldConfig):
        self.world = world
        self._sessions: dict[str, GameSession] = {}
        self._lock = RLock()

    def create_session(self) -> GameSession:
        """Create and store a new game session with a unique ID."""

        with self._lock:
            session_id = str(uuid4())

            session = create_game_session(
                self.world,
                session_id,
            )

            validate_game_state(session, self.world)

            # Store an independent copy.
            self._sessions[session_id] = session.model_copy(deep=True)

            # Return another independent copy.
            return session.model_copy(deep=True)

    def get_session(self, session_id: str) -> GameSession:
        """Retrieve a session without exposing the stored object."""

        with self._lock:
            if session_id not in self._sessions:
                raise SessionNotFoundError(
                    f"Session '{session_id}' was not found."
                )

            stored_session = self._sessions[session_id]

            # Revalidate the stored data.
            session = GameSession.model_validate(
                stored_session.model_dump()
            )
            validate_game_state(session, self.world)

            return session

    def save_session(self, session: GameSession) -> GameSession:
        """
        Validate and save changes to an existing session.

        Saving does not create a new session. The session must
        already have been created by this manager.
        """

        with self._lock:
            session_id = session.session_id

            if session_id not in self._sessions:
                raise SessionNotFoundError(
                    f"Session '{session_id}' was not found."
                )

            # Rebuild the model to run Pydantic validation again.
            validated_session = GameSession.model_validate(
                session.model_dump()
            )

            # Check game-specific rules such as item conservation.
            validate_game_state(validated_session, self.world)

            # Store an independent copy.
            self._sessions[session_id] = (
                validated_session.model_copy(deep=True)
            )

            return validated_session.model_copy(deep=True)

    def reset_session(self, session_id: str) -> GameSession:
        """Restart a session while preserving its session ID."""

        with self._lock:
            if session_id not in self._sessions:
                raise SessionNotFoundError(
                    f"Session '{session_id}' was not found."
                )

            new_session = create_game_session(
                self.world,
                session_id,
            )

            validate_game_state(new_session, self.world)

            self._sessions[session_id] = new_session.model_copy(
                deep=True
            )

            return new_session.model_copy(deep=True)

    def delete_session(self, session_id: str) -> None:
        """Permanently remove a session from the in-memory store."""

        with self._lock:
            if session_id not in self._sessions:
                raise SessionNotFoundError(
                    f"Session '{session_id}' was not found."
                )

            del self._sessions[session_id]

    def list_session_ids(self) -> list[str]:
        """Return the IDs of all currently stored sessions."""

        with self._lock:
            return list(self._sessions.keys())