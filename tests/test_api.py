from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.ai_parser import MockActionParser, ParserServiceError
from src.api import create_app
from src.database import SQLiteSessionManager
from src.mock_fixtures import MOCK_FIXTURES
from src.world_loader import load_world


@pytest.fixture
def api_setup(tmp_path):
    root = Path(__file__).resolve().parents[1]
    world = load_world(root / "last_light_spec" / "world.yaml")
    manager = SQLiteSessionManager(tmp_path / "api.db", world)
    parser = MockActionParser(MOCK_FIXTURES)
    app = create_app(world, manager, parser, serve_frontend=False)
    return TestClient(app), manager, world


def test_health_endpoint(api_setup):
    client, _, _ = api_setup
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_new_game_creates_persisted_session(api_setup):
    client, manager, _ = api_setup
    response = client.post("/api/new")
    assert response.status_code == 200
    data = response.json()
    session = manager.get_session(data["session_id"])
    assert session.player.current_room == "harbor"
    assert data["session"]["player"]["health"] == 10
    map_rooms = {room["id"]: room for room in data["map"]["rooms"]}
    assert map_rooms["harbor"]["exits"]["north"]["destination"] == "courtyard"
    assert map_rooms["cottage"]["exits"]["east"] == {
        "destination": "archive",
        "locked": True,
    }
    assert data["map"]["item_names"]["brass_key"] == "Brass key"


def test_turn_endpoint_executes_action(api_setup):
    client, manager, _ = api_setup
    session_id = client.post("/api/new").json()["session_id"]
    response = client.post("/api/turn", json={
        "session_id": session_id, "player_text": "pick up the rope"
    })
    assert response.status_code == 200
    assert response.json()["session"]["player"]["inventory"] == ["rope"]
    assert response.json()["map"]["item_names"]["rope"] == "Rope"
    assert manager.get_session(session_id).player.inventory == ["rope"]


def test_unknown_session_returns_404(api_setup):
    client, _, _ = api_setup
    response = client.post("/api/turn", json={
        "session_id": "missing", "player_text": "look around"
    })
    assert response.status_code == 404


def test_invalid_request_returns_400(api_setup):
    client, _, _ = api_setup
    response = client.post("/api/turn", json={
        "session_id": "", "player_text": "look around"
    })
    assert response.status_code == 400


def test_clarification_does_not_mutate_session(api_setup):
    client, manager, _ = api_setup
    session_id = client.post("/api/new").json()["session_id"]
    before = manager.get_session(session_id).model_dump()
    response = client.post("/api/turn", json={
        "session_id": session_id, "player_text": "use the key"
    })
    assert response.status_code == 200
    assert response.json()["needs_clarification"] is True
    assert manager.get_session(session_id).model_dump() == before


def test_parser_failure_returns_503_and_preserves_state(api_setup):
    client, manager, _ = api_setup
    session_id = client.post("/api/new").json()["session_id"]
    before = manager.get_session(session_id).model_dump()

    def unavailable(*args, **kwargs):
        raise ParserServiceError("model offline")

    client.app.state.parser.parse = unavailable
    response = client.post("/api/turn", json={
        "session_id": session_id, "player_text": "pick up the rope"
    })
    assert response.status_code == 503
    assert manager.get_session(session_id).model_dump() == before


def test_finished_session_is_immutable(api_setup):
    client, manager, _ = api_setup
    session_id = client.post("/api/new").json()["session_id"]
    session = manager.get_session(session_id)
    session.player.status = "won"
    manager.save_session(session)
    before = manager.get_session(session_id).model_dump()

    response = client.post("/api/turn", json={
        "session_id": session_id, "player_text": "go west"
    })
    assert response.status_code == 200
    assert response.json()["action_results"][0]["reason"] == "game_over"
    assert manager.get_session(session_id).model_dump() == before


def test_frontend_is_served(api_setup, tmp_path):
    from pathlib import Path
    from src.api import create_app
    from src.ai_parser import MockActionParser
    from src.mock_fixtures import MOCK_FIXTURES

    _, manager, world = api_setup
    app = create_app(world, manager, MockActionParser(MOCK_FIXTURES))
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert "The Last Light" in response.text


def test_narrator_failure_returns_503_without_persisting_turn(api_setup):
    client, manager, _ = api_setup
    session_id = client.post("/api/new").json()["session_id"]
    before = manager.get_session(session_id).model_dump()

    def narrator_failure(_turn_result):
        raise ParserServiceError("narrator offline")

    client.app.state.turn_service.narrator.narrate = narrator_failure
    response = client.post("/api/turn", json={
        "session_id": session_id, "player_text": "pick up the rope"
    })
    assert response.status_code == 503
    assert manager.get_session(session_id).model_dump() == before
