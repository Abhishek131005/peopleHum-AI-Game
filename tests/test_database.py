from pathlib import Path

import pytest

from src.database import SQLiteSessionManager
from src.state_manager import SessionNotFoundError
from src.world_loader import load_world


@pytest.fixture
def world():
    root = Path(__file__).resolve().parents[1]
    return load_world(root / "last_light_spec" / "world.yaml")


def test_session_persists_across_manager_instances(world, tmp_path):
    db = tmp_path / "game.db"
    first = SQLiteSessionManager(db, world)
    session = first.create_session()
    session.player.coins = 4
    first.save_session(session)
    second = SQLiteSessionManager(db, world)
    restored = second.get_session(session.session_id)
    assert restored.player.coins == 4
    assert restored.player.current_room == "harbor"


def test_unknown_session_raises(world, tmp_path):
    manager = SQLiteSessionManager(tmp_path / "game.db", world)
    with pytest.raises(SessionNotFoundError):
        manager.get_session("unknown")


def test_invalid_state_is_not_persisted(world, tmp_path):
    manager = SQLiteSessionManager(tmp_path / "game.db", world)
    session = manager.create_session()
    session.player.inventory.append("not_a_real_item")
    with pytest.raises(ValueError):
        manager.save_session(session)
    assert manager.get_session(session.session_id).player.inventory == []


def test_delete_session(world, tmp_path):
    manager = SQLiteSessionManager(tmp_path / "game.db", world)
    session = manager.create_session()
    manager.delete_session(session.session_id)
    with pytest.raises(SessionNotFoundError):
        manager.get_session(session.session_id)
