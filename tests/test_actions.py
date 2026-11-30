
import pytest
from pydantic import ValidationError

from src.actions import GameAction, ActionBatch


def test_valid_move_action():
    action = GameAction(
        type="move",
        direction="north",
    )

    assert action.type == "move"
    assert action.direction == "north"


def test_valid_take_action():
    action = GameAction(
        type="take",
        item_id="wire",
    )

    assert action.item_id == "wire"


def test_valid_use_action():
    action = GameAction(
        type="use",
        item_id="rope",
        target="harbor_anchor",
    )

    assert action.item_id == "rope"
    assert action.target == "harbor_anchor"


def test_valid_talk_action():
    action = GameAction(
        type="talk",
        character_id="marlo",
    )

    assert action.character_id == "marlo"


def test_buy_defaults_to_one_item():
    action = GameAction(
        type="buy",
        item_id="matches",
    )

    assert action.quantity == 1


def test_buy_multiple_items():
    action = GameAction(
        type="buy",
        item_id="medkit",
        quantity=2,
    )

    assert action.quantity == 2


def test_sell_action():
    action = GameAction(
        type="sell",
        item_id="bread",
        quantity=1,
    )

    assert action.type == "sell"
    assert action.quantity == 1


def test_identifier_normalization():
    action = GameAction(
        type="take",
        item_id="  WIRE  ",
    )

    assert action.item_id == "wire"


def test_invalid_action_type():
    with pytest.raises(ValidationError):
        GameAction(type="teleport")


def test_invalid_direction():
    with pytest.raises(ValidationError):
        GameAction(
            type="move",
            direction="up",
        )


def test_move_requires_direction():
    with pytest.raises(ValidationError):
        GameAction(type="move")


def test_take_requires_item():
    with pytest.raises(ValidationError):
        GameAction(type="take")


def test_use_requires_target():
    with pytest.raises(ValidationError):
        GameAction(
            type="use",
            item_id="rope",
        )


def test_talk_requires_character():
    with pytest.raises(ValidationError):
        GameAction(type="talk")


def test_look_does_not_accept_item():
    with pytest.raises(ValidationError):
        GameAction(
            type="look",
            item_id="rope",
        )


def test_quantity_must_be_positive():
    with pytest.raises(ValidationError):
        GameAction(
            type="buy",
            item_id="matches",
            quantity=0,
        )


def test_non_purchase_action_rejects_quantity():
    with pytest.raises(ValidationError):
        GameAction(
            type="take",
            item_id="wire",
            quantity=2,
        )


def test_unknown_field_is_rejected():
    with pytest.raises(ValidationError):
        GameAction(
            type="move",
            direction="north",
            health=100,
        )


def test_valid_action_batch():
    batch = ActionBatch(
        actions=[
            GameAction(
                type="move",
                direction="north",
            ),
            GameAction(
                type="take",
                item_id="wire",
            ),
        ]
    )

    assert len(batch.actions) == 2
    assert batch.actions[0].type == "move"
    assert batch.actions[1].type == "take"


def test_empty_action_batch_is_rejected():
    with pytest.raises(ValidationError):
        ActionBatch(actions=[])


def test_action_batch_over_limit_is_rejected():
    actions = [
        GameAction(type="look")
        for _ in range(11)
    ]

    with pytest.raises(ValidationError):
        ActionBatch(actions=actions)