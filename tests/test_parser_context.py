from pathlib import Path

from src.game_models import create_game_session
from src.parser_context import build_parser_context
from src.world_loader import load_world


def test_parser_context_contains_only_current_visible_information():
    root = Path(__file__).resolve().parents[1]
    world = load_world(root / "last_light_spec" / "world.yaml")
    session = create_game_session(world, "context-test")
    context = build_parser_context(world, session)

    assert context["current_room"]["id"] == "harbor"
    assert context["health"] == 10
    assert context["coins"] == 8
    assert {item["id"] for item in context["visible_items"]} == {"rope", "lantern"}
    assert context["inventory"] == []
    assert context["exits"]["north"]["destination"] == "courtyard"
    assert context["exits"]["east"]["destination"] == "shop"
    assert context["visible_characters"] == []
    assert context["visible_features"] == ["harbor_anchor"]


def test_parser_context_marks_archive_door_locked():
    root = Path(__file__).resolve().parents[1]
    world = load_world(root / "last_light_spec" / "world.yaml")
    session = create_game_session(world, "door-context-test")
    session.player.current_room = "cottage"
    context = build_parser_context(world, session)
    assert context["exits"]["east"]["locked"] is True
    session.flags["brass_door_unlocked"] = True
    context = build_parser_context(world, session)
    assert context["exits"]["east"]["locked"] is False
