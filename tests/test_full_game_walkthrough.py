from pathlib import Path

from fastapi.testclient import TestClient

from src.actions import GameAction
from src.ai_parser import MockActionParser
from src.api import create_app
from src.database import SQLiteSessionManager
from src.game_engine import GameEngine
from src.game_models import create_game_session, validate_game_state
from src.mock_fixtures import MOCK_FIXTURES
from src.narrator import GameNarrator
from src.world_loader import load_world


WALKTHROUGH_COMMANDS = [
    "Look around",
    "Take the rope",
    "Use the rope on the harbor anchor",
    "Drop the rope",
    "Go east",
    "Talk to Marlo",
    "Buy the matches",
    "Go west, then go north",
    "Take the copper wire",
    "Go north",
    "Take the brass key",
    "Use the brass key on the archive door",
    "Go east",
    "Take the oil flask",
    "Take the iron key",
    "Drop the brass key",
    "Go west, go south, go west",
    "Take the metal gear",
    "Use the metal gear on the generator",
    "Use the copper wire on the generator",
    "Go north",
    "Take the spare bulb",
    "Use the iron key on the lantern door",
    "Go east",
    "Use the spare bulb on the beacon",
    "Use the oil flask on the beacon",
    "Use the matches on the beacon",
]


def test_complete_winning_walkthrough_and_terminal_immutability():
    root = Path(__file__).resolve().parents[1]
    world = load_world(root / "last_light_spec" / "world.yaml")
    engine = GameEngine(world)
    session = create_game_session(world, "full-walkthrough")

    def turn(*actions):
        nonlocal session
        result = engine.execute_turn(session, [GameAction(**a) for a in actions])
        assert result.action_results
        assert all(item.success for item in result.action_results), [
            (item.reason, item.message) for item in result.action_results
        ]
        session = result.session
        validate_game_state(session, world)

    turn({"type": "take", "item_id": "rope"})
    turn({"type": "use", "item_id": "rope", "target": "harbor_anchor"})
    turn({"type": "drop", "item_id": "rope"})
    turn({"type": "move", "direction": "east"})
    turn({"type": "talk", "character_id": "marlo"})
    turn({"type": "trade", "operation": "buy", "item_id": "matches"})
    turn({"type": "move", "direction": "west"}, {"type": "move", "direction": "north"})
    turn({"type": "take", "item_id": "wire"})
    turn({"type": "move", "direction": "north"})
    turn({"type": "take", "item_id": "brass_key"})
    turn({"type": "use", "item_id": "brass_key", "target": "archive_door"})
    turn({"type": "move", "direction": "east"})
    turn({"type": "take", "item_id": "oil_flask"})
    turn({"type": "take", "item_id": "iron_key"})
    turn({"type": "drop", "item_id": "brass_key"})
    turn({"type": "move", "direction": "west"}, {"type": "move", "direction": "south"}, {"type": "move", "direction": "west"})
    turn({"type": "take", "item_id": "gear"})
    turn({"type": "use", "item_id": "gear", "target": "generator"})
    turn({"type": "use", "item_id": "wire", "target": "generator"})
    turn({"type": "move", "direction": "north"})
    turn({"type": "take", "item_id": "spare_bulb"})
    turn({"type": "use", "item_id": "iron_key", "target": "lantern_door"})
    turn({"type": "move", "direction": "east"})
    turn({"type": "use", "item_id": "spare_bulb", "target": "beacon"})
    turn({"type": "use", "item_id": "oil_flask", "target": "beacon"})
    turn({"type": "use", "item_id": "matches", "target": "beacon"})

    assert session.player.current_room == "lantern"
    assert session.player.status == "won"
    assert session.player.health == 10
    assert session.player.coins == 5
    assert session.player.inventory == ["iron_key"]
    assert session.flags["beacon_lit"] is True
    assert set(session.consumed_items) == {
        "gear", "wire", "spare_bulb", "oil_flask", "matches"
    }

    before = session.model_dump()
    terminal = engine.execute_turn(
        session, [GameAction(type="move", direction="west")]
    )
    assert terminal.session.model_dump() == before
    assert terminal.action_results[0].reason == "game_over"


def test_mock_api_completes_documented_walkthrough(tmp_path):
    root = Path(__file__).resolve().parents[1]
    world = load_world(root / "last_light_spec" / "world.yaml")
    session_manager = SQLiteSessionManager(tmp_path / "sessions.db", world)
    app = create_app(
        world,
        session_manager,
        MockActionParser(MOCK_FIXTURES),
        narrator=GameNarrator(),
        serve_frontend=False,
    )

    with TestClient(app) as client:
        response = client.post("/api/new")
        assert response.status_code == 200
        session_id = response.json()["session_id"]

        for command in WALKTHROUGH_COMMANDS:
            response = client.post(
                "/api/turn",
                json={"session_id": session_id, "player_text": command},
            )
            assert response.status_code == 200, (command, response.text)
            result = response.json()
            assert result["needs_clarification"] is False, command
            assert all(action["success"] for action in result["action_results"]), (
                command,
                result["action_results"],
            )

    final_session = session_manager.get_session(session_id)
    assert final_session.player.current_room == "lantern"
    assert final_session.player.status == "won"
    assert final_session.player.health == 10
    assert final_session.player.coins == 5
    assert final_session.player.inventory == ["iron_key"]
    assert final_session.flags["beacon_lit"] is True
    assert set(final_session.consumed_items) == {
        "gear", "wire", "spare_bulb", "oil_flask", "matches"
    }
