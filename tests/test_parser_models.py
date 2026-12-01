
import pytest
from pydantic import ValidationError

from src.parser_models import ParsedTurn


def test_valid_single_action():
    result = ParsedTurn(
        actions=[
            {
                "type": "take",
                "item_id": "rope"
            }
        ]
    )

    assert len(result.actions) == 1
    assert result.actions[0].type == "take"
    assert result.needs_clarification is False


def test_valid_multiple_actions():
    result = ParsedTurn(
        actions=[
            {
                "type": "take",
                "item_id": "rope"
            },
            {
                "type": "use",
                "item_id": "rope",
                "target": "harbor_anchor"
            }
        ]
    )

    assert len(result.actions) == 2


def test_valid_clarification():
    result = ParsedTurn(
        actions=[],
        needs_clarification=True,
        clarification_question="Which key do you mean?"
    )

    assert result.actions == []
    assert result.needs_clarification is True


def test_clarification_requires_question():
    with pytest.raises(ValidationError):
        ParsedTurn(
            actions=[],
            needs_clarification=True
        )


def test_clarification_cannot_contain_actions():
    with pytest.raises(ValidationError):
        ParsedTurn(
            actions=[
                {
                    "type": "take",
                    "item_id": "rope"
                }
            ],
            needs_clarification=True,
            clarification_question="Which rope?"
        )


def test_question_not_allowed_without_clarification():
    with pytest.raises(ValidationError):
        ParsedTurn(
            actions=[],
            needs_clarification=False,
            clarification_question="What do you mean?"
        )


def test_invalid_action_rejected():
    with pytest.raises(ValidationError):
        ParsedTurn(
            actions=[
                {
                    "type": "fly",
                    "direction": "north"
                }
            ]
        )


def test_extra_fields_rejected():
    with pytest.raises(ValidationError):
        ParsedTurn(
            actions=[],
            unexpected_field="invalid"
        )


def test_more_than_ten_actions_rejected():
    actions = [
        {"type": "look"}
        for _ in range(11)
    ]

    with pytest.raises(ValidationError):
        ParsedTurn(actions=actions)

def test_empty_actions_require_clarification():
    with pytest.raises(ValidationError):
        ParsedTurn(
            actions=[],
            needs_clarification=False,
            clarification_question=None,
        )