
import pytest

from pydantic import ValidationError

from src.actions import GameAction, ActionBatch


# ==================================================
# 1. VALID ACTION TESTS
# ==================================================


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
        item_id="rope",
    )

    assert action.item_id == "rope"


def test_valid_drop_action():

    action = GameAction(
        type="drop",
        item_id="rope",
    )

    assert action.item_id == "rope"


def test_valid_use_action_with_target():

    action = GameAction(
        type="use",
        item_id="rope",
        target="harbor_anchor",
    )

    assert action.item_id == "rope"
    assert action.target == "harbor_anchor"


def test_use_action_without_target():

    action = GameAction(
        type="use",
        item_id="bread",
    )

    assert action.item_id == "bread"
    assert action.target is None


def test_valid_talk_action():

    action = GameAction(
        type="talk",
        character_id="marlo",
    )

    assert action.character_id == "marlo"


def test_talk_action_with_optional_topic():

    action = GameAction(
        type="talk",
        character_id="marlo",
        topic="generator",
    )

    assert action.character_id == "marlo"
    assert action.topic == "generator"


def test_valid_buy_trade():

    action = GameAction(
        type="trade",
        operation="buy",
        item_id="matches",
    )

    assert action.type == "trade"
    assert action.operation == "buy"
    assert action.item_id == "matches"


def test_valid_sell_trade():

    action = GameAction(
        type="trade",
        operation="sell",
        item_id="bread",
    )

    assert action.type == "trade"
    assert action.operation == "sell"
    assert action.item_id == "bread"


def test_valid_look_action():

    action = GameAction(
        type="look",
    )

    assert action.type == "look"


def test_look_action_with_target():

    action = GameAction(
        type="look",
        target="harbor_anchor",
    )

    assert action.target == "harbor_anchor"


def test_valid_inventory_action():

    action = GameAction(
        type="inventory",
    )

    assert action.type == "inventory"


# ==================================================
# 2. IDENTIFIER NORMALIZATION
# ==================================================


def test_identifier_normalization():

    action = GameAction(
        type="take",
        item_id="  ROPE  ",
    )

    assert action.item_id == "rope"


def test_target_normalization():

    action = GameAction(
        type="use",
        item_id="ROPE",
        target=" HARBOR_ANCHOR ",
    )

    assert action.item_id == "rope"
    assert action.target == "harbor_anchor"


def test_character_normalization():

    action = GameAction(
        type="talk",
        character_id=" MARLO ",
    )

    assert action.character_id == "marlo"


# ==================================================
# 3. INVALID ACTION TESTS
# ==================================================


def test_invalid_action_type():

    with pytest.raises(ValidationError):

        GameAction(
            type="attack",
        )


def test_old_buy_action_is_rejected():

    with pytest.raises(ValidationError):

        GameAction(
            type="buy",
            item_id="matches",
        )


def test_old_sell_action_is_rejected():

    with pytest.raises(ValidationError):

        GameAction(
            type="sell",
            item_id="bread",
        )


def test_old_help_action_is_rejected():

    with pytest.raises(ValidationError):

        GameAction(
            type="help",
        )


def test_invalid_direction():

    with pytest.raises(ValidationError):

        GameAction(
            type="move",
            direction="up",
        )


def test_move_requires_direction():

    with pytest.raises(ValidationError):

        GameAction(
            type="move",
        )


def test_take_requires_item():

    with pytest.raises(ValidationError):

        GameAction(
            type="take",
        )


def test_drop_requires_item():

    with pytest.raises(ValidationError):

        GameAction(
            type="drop",
        )


def test_use_requires_item():

    with pytest.raises(ValidationError):

        GameAction(
            type="use",
        )


def test_talk_requires_character():

    with pytest.raises(ValidationError):

        GameAction(
            type="talk",
        )


def test_trade_requires_operation():

    with pytest.raises(ValidationError):

        GameAction(
            type="trade",
            item_id="matches",
        )


def test_trade_requires_item():

    with pytest.raises(ValidationError):

        GameAction(
            type="trade",
            operation="buy",
        )


def test_trade_rejects_invalid_operation():

    with pytest.raises(ValidationError):

        GameAction(
            type="trade",
            operation="exchange",
            item_id="matches",
        )


# ==================================================
# 4. UNEXPECTED FIELD TESTS
# ==================================================


def test_look_rejects_item_id():

    with pytest.raises(ValidationError):

        GameAction(
            type="look",
            item_id="rope",
        )


def test_inventory_rejects_extra_fields():

    with pytest.raises(ValidationError):

        GameAction(
            type="inventory",
            item_id="rope",
        )


def test_trade_rejects_quantity():

    with pytest.raises(ValidationError):

        GameAction(
            type="trade",
            operation="buy",
            item_id="matches",
            quantity=2,
        )


def test_move_rejects_item_id():

    with pytest.raises(ValidationError):

        GameAction(
            type="move",
            direction="north",
            item_id="rope",
        )


def test_empty_identifier_is_rejected():

    with pytest.raises(ValidationError):

        GameAction(
            type="take",
            item_id="   ",
        )


def test_unknown_field_is_rejected():

    with pytest.raises(ValidationError):

        GameAction(
            type="take",
            item_id="rope",
            unknown_field="value",
        )


# ==================================================
# 5. ACTION BATCH TESTS
# ==================================================


def test_valid_action_batch():

    batch = ActionBatch(
        actions=[
            GameAction(
                type="take",
                item_id="rope",
            ),
            GameAction(
                type="move",
                direction="north",
            ),
        ]
    )

    assert len(batch.actions) == 2


def test_empty_action_batch_is_rejected():

    with pytest.raises(ValidationError):

        ActionBatch(
            actions=[],
        )


def test_action_batch_over_limit_is_rejected():

    actions = [
        GameAction(
            type="inventory",
        )
        for _ in range(11)
    ]

    with pytest.raises(ValidationError):

        ActionBatch(
            actions=actions,
        )