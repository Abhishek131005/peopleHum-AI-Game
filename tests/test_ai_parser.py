import json

import pytest
import requests

from src.ai_parser import AIActionParser, MockActionParser, ParserServiceError
from src.parser_models import ParsedTurn


def valid_response():
    return {
        "actions": [{"type": "take", "item_id": "rope"}],
        "needs_clarification": False,
        "clarification_question": None,
    }


class FakeResponse:
    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        pass

    def json(self):
        return {"message": {"content": json.dumps(self.content)}}


def test_mock_parser_returns_single_action():
    parser = MockActionParser({"pick up the rope": valid_response()})
    result = parser.parse("Pick up the rope", {})
    assert isinstance(result, ParsedTurn)
    assert result.actions[0].type == "take"
    assert result.actions[0].item_id == "rope"


def test_mock_parser_returns_clarification():
    parser = MockActionParser({"use the key": {
        "actions": [], "needs_clarification": True,
        "clarification_question": "Which key do you mean?",
    }})
    result = parser.parse("use the key", {})
    assert result.needs_clarification
    assert result.actions == []


def test_mock_parser_rejects_unknown_fixture():
    with pytest.raises(ParserServiceError):
        MockActionParser({}).parse("unknown", {})


def test_mock_parser_rejects_empty_input():
    with pytest.raises(ValueError):
        MockActionParser({}).parse("", {})


def test_ollama_parser_sends_schema_and_parses_output():
    calls = {}

    def fake_post(url, **kwargs):
        calls["url"] = url
        calls.update(kwargs)
        return FakeResponse(valid_response())

    parser = AIActionParser(
        model="test-model", base_url="http://localhost:11434",
        http_post=fake_post,
    )
    result = parser.parse("Pick up the rope", {"current_room": {"id": "harbor"}})

    assert result.actions[0].item_id == "rope"
    assert calls["url"] == "http://localhost:11434/api/chat"
    assert calls["json"]["model"] == "test-model"
    assert calls["json"]["format"] == ParsedTurn.model_json_schema()
    assert calls["json"]["stream"] is False
    assert calls["json"]["think"] is False
    assert calls["json"]["options"]["num_predict"] == 512
    assert len(calls["json"]["messages"]) == 2


def test_ollama_parser_treats_blank_optional_fields_as_omitted():
    response = {
        "actions": [
            {"type": "look", "target": ""},
            {"type": "talk", "character_id": "marlo", "topic": "  "},
        ],
        "needs_clarification": False,
        "clarification_question": None,
    }
    parser = AIActionParser(http_post=lambda *args, **kwargs: FakeResponse(response))

    result = parser.parse("Look around", {})

    assert result.actions[0].target is None
    assert result.actions[1].topic is None


def test_ollama_parser_repairs_unambiguous_misplaced_arguments():
    response = {
        "actions": [
            {"type": "take", "target": "Rope"},
            {"type": "move", "target": "north"},
            {"type": "look", "target": "around"},
        ],
        "needs_clarification": False,
        "clarification_question": None,
    }
    context = {
        "visible_items": [{"id": "rope", "name": "Rope"}],
        "exits": {"north": {"destination": "courtyard"}},
    }
    parser = AIActionParser(http_post=lambda *args, **kwargs: FakeResponse(response))

    result = parser.parse("Take the rope, go north, then look around", context)

    assert result.actions[0].item_id == "rope"
    assert result.actions[0].target is None
    assert result.actions[1].direction == "north"
    assert result.actions[1].target is None
    assert result.actions[2].target is None


def test_ollama_parser_repairs_use_item_and_visible_target_fields():
    response = {
        "actions": [
            {"type": "use", "target": "harbor anchor", "topic": "Rope"},
        ],
        "needs_clarification": False,
        "clarification_question": None,
    }
    context = {
        "inventory": [{"id": "rope", "name": "Rope"}],
        "visible_features": ["harbor_anchor"],
    }
    parser = AIActionParser(http_post=lambda *args, **kwargs: FakeResponse(response))

    result = parser.parse("Use the rope on the harbor anchor", context)

    assert result.actions[0].item_id == "rope"
    assert result.actions[0].target == "harbor_anchor"


def test_ollama_parser_repairs_qwen_archive_door_response():
    response = {
        "actions": [
            {"type": "use", "target": "archive_door", "operation": "buy"},
        ],
        "needs_clarification": False,
        "clarification_question": None,
    }
    context = {
        "inventory": [
            {"id": "matches", "name": "Matches"},
            {"id": "brass_key", "name": "Brass key"},
        ],
        "visible_features": ["archive_door"],
    }
    parser = AIActionParser(http_post=lambda *args, **kwargs: FakeResponse(response))

    result = parser.parse("Use the brass key on the archive door", context)

    assert result.actions[0].item_id == "brass_key"
    assert result.actions[0].target == "archive_door"
    assert result.actions[0].operation is None


def test_ollama_parser_repairs_trade_and_talk_arguments():
    response = {
        "actions": [
            {"type": "talk", "target": "Marlo"},
            {"type": "trade", "operation": "buy", "topic": "Matches"},
        ],
        "needs_clarification": False,
        "clarification_question": None,
    }
    context = {
        "visible_characters": [{"id": "marlo", "name": "Marlo"}],
        "shop_stock": ["matches"],
    }
    parser = AIActionParser(http_post=lambda *args, **kwargs: FakeResponse(response))

    result = parser.parse("Talk to Marlo, then buy the matches", context)

    assert result.actions[0].character_id == "marlo"
    assert result.actions[1].item_id == "matches"


def test_ollama_parser_repairs_qwen_buy_matches_response():
    response = {
        "actions": [
            {"type": "trade", "operation": "buy"},
        ],
        "needs_clarification": False,
        "clarification_question": None,
    }
    context = {
        "visible_characters": [{"id": "marlo", "name": "Marlo"}],
        "shop_stock": ["matches", "medkit"],
    }
    parser = AIActionParser(http_post=lambda *args, **kwargs: FakeResponse(response))

    result = parser.parse("Buy the matches", context)

    assert result.actions[0].operation == "buy"
    assert result.actions[0].item_id == "matches"
    assert result.actions[0].target is None


def test_ollama_parser_still_rejects_blank_required_fields():
    response = {
        "actions": [{"type": "take", "item_id": ""}],
        "needs_clarification": False,
        "clarification_question": None,
    }
    parser = AIActionParser(http_post=lambda *args, **kwargs: FakeResponse(response))

    with pytest.raises(ParserServiceError):
        parser.parse("Take the rope", {})


def test_ollama_parser_handles_connection_failure():
    def fail_post(*args, **kwargs):
        raise requests.ConnectionError("offline")

    parser = AIActionParser(http_post=fail_post)
    with pytest.raises(ParserServiceError):
        parser.parse("Pick up the rope", {})


def test_ollama_parser_rejects_invalid_json_shape():
    parser = AIActionParser(http_post=lambda *a, **k: FakeResponse({"wrong": True}))
    with pytest.raises(ParserServiceError):
        parser.parse("Pick up the rope", {})


def test_ollama_narrator_uses_engine_results_only():
    from types import SimpleNamespace
    from src.narrator import OllamaNarrator

    captured = {}

    class NarratorResponse(FakeResponse):
        def json(self):
            return {"message": {"content": "You safely enter the courtyard."}}

    def fake_post(url, **kwargs):
        captured.update(kwargs)
        return NarratorResponse({})

    player = SimpleNamespace(
        current_room="courtyard", health=10, coins=8,
        inventory=[], status="playing",
    )
    session = SimpleNamespace(player=player, flags={})
    action_result = SimpleNamespace(success=True, message="Moved north.", reason=None)
    turn = SimpleNamespace(session=session, action_results=[action_result])

    narrator = OllamaNarrator(http_post=fake_post)
    assert narrator.narrate(turn) == "You safely enter the courtyard."
    assert captured["json"]["think"] is False
    supplied = captured["json"]["messages"][1]["content"]
    assert '"room": "courtyard"' in supplied
    assert "Moved north." in supplied


def test_ollama_narrator_falls_back_when_model_returns_meta_commentary(caplog):
    from types import SimpleNamespace
    from src.narrator import OllamaNarrator

    class NarratorResponse(FakeResponse):
        def json(self):
            return {
                "message": {
                    "content": (
                        "We are given the action results. We must write a "
                        "concise response using only the final state."
                    )
                }
            }

    def fake_post(url, **kwargs):
        return NarratorResponse({})

    player = SimpleNamespace(
        current_room="courtyard", health=10, coins=8,
        inventory=[], status="playing",
    )
    session = SimpleNamespace(player=player, flags={})
    action_result = SimpleNamespace(
        success=True, message="You moved north to courtyard.", reason=None,
    )
    turn = SimpleNamespace(session=session, action_results=[action_result])

    narration = OllamaNarrator(http_post=fake_post).narrate(turn)

    assert narration == "You moved north to courtyard."
    assert "meta-commentary" in caplog.text
