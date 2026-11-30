from pathlib import Path

import pytest

from src.state_manager import (
    SessionManager,
    SessionNotFoundError,
)
from src.world_loader import load_world


@pytest.fixture
def manager():
    """Create a manager using the actual Last Light world."""

    project_root = Path(__file__).resolve().parents[1]
    world_path = project_root / "last_light_spec" / "world.yaml"

    world = load_world(world_path)

    return SessionManager(world)


def test_create_session(manager):
    session = manager.create_session()

    assert session.session_id
    assert session.player.current_room == "harbor"
    assert session.player.health == 10
    assert session.player.coins == 8
    assert session.player.inventory == []
    assert session.player.status == "playing"


def test_create_multiple_sessions(manager):
    session1 = manager.create_session()
    session2 = manager.create_session()

    assert session1.session_id != session2.session_id
    assert len(manager.list_session_ids()) == 2


def test_get_session(manager):
    created = manager.create_session()

    retrieved = manager.get_session(created.session_id)

    assert retrieved.session_id == created.session_id
    assert retrieved.player.current_room == "harbor"


def test_save_session(manager):
    session = manager.create_session()

    session.player.coins = 5

    saved = manager.save_session(session)
    retrieved = manager.get_session(session.session_id)

    assert saved.player.coins == 5
    assert retrieved.player.coins == 5


def test_external_changes_do_not_modify_stored_session(manager):
    session = manager.create_session()

    # Change the object returned by create_session.
    session.player.coins = 0

    # The manager's stored copy should remain unchanged.
    retrieved = manager.get_session(session.session_id)

    assert retrieved.player.coins == 8


def test_get_session_returns_independent_copy(manager):
    session = manager.create_session()

    retrieved = manager.get_session(session.session_id)
    retrieved.player.coins = 1

    # Changing the retrieved object must not affect storage.
    another_retrieval = manager.get_session(session.session_id)

    assert another_retrieval.player.coins == 8


def test_reset_session(manager):
    session = manager.create_session()
    original_id = session.session_id

    session.player.coins = 2
    session = manager.save_session(session)

    reset = manager.reset_session(original_id)

    assert reset.session_id == original_id
    assert reset.player.current_room == "harbor"
    assert reset.player.health == 10
    assert reset.player.coins == 8
    assert reset.player.inventory == []
    assert reset.player.status == "playing"


def test_delete_session(manager):
    session = manager.create_session()

    manager.delete_session(session.session_id)

    assert session.session_id not in manager.list_session_ids()

    with pytest.raises(SessionNotFoundError):
        manager.get_session(session.session_id)


def test_get_nonexistent_session(manager):
    with pytest.raises(SessionNotFoundError):
        manager.get_session("does-not-exist")


def test_save_nonexistent_session(manager):
    session = manager.create_session()
    session.session_id = "does-not-exist"

    with pytest.raises(SessionNotFoundError):
        manager.save_session(session)


def test_reset_nonexistent_session(manager):
    with pytest.raises(SessionNotFoundError):
        manager.reset_session("does-not-exist")


def test_delete_nonexistent_session(manager):
    with pytest.raises(SessionNotFoundError):
        manager.delete_session("does-not-exist")


def test_invalid_state_is_not_saved(manager):
    session = manager.create_session()

    # An item that does not exist in world.yaml.
    session.player.inventory.append("fake_item")

    with pytest.raises(ValueError):
        manager.save_session(session)

    # The original stored session must remain valid and unchanged.
    retrieved = manager.get_session(session.session_id)

    assert retrieved.player.inventory == []
    assert retrieved.player.coins == 8
