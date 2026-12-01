
"""Tests for the deterministic game engine."""

from pathlib import Path

import pytest

from src.actions import GameAction
from src.game_engine import GameEngine
from src.game_models import create_game_session, validate_game_state
from src.world_loader import load_world
from src.parser_context import build_parser_context


# --------------------------------------------------
# FIXTURES AND HELPERS
# --------------------------------------------------

@pytest.fixture
def world():
    """Load the actual game world configuration."""

    project_root = Path(__file__).resolve().parents[1]
    world_path = project_root / "last_light_spec" / "world.yaml"

    return load_world(world_path)


@pytest.fixture
def engine(world):
    """Create a fresh game engine."""

    return GameEngine(world)


@pytest.fixture
def session(world):
    """Create a fresh player session."""

    return create_game_session(world, session_id="test-session")


def perform(engine, session, action):
    """Execute one action and return its TurnResult."""

    return engine.execute_turn(session, [action])


def assert_item_conservation(session, world):
    """Verify that every canonical item exists in exactly one location."""

    all_items = []

    all_items.extend(session.player.inventory)
    all_items.extend(session.shop_stock)
    all_items.extend(session.consumed_items)

    for room_items in session.room_items.values():
        all_items.extend(room_items)

    assert len(all_items) == len(set(all_items))
    assert set(all_items) == set(world.items.keys())


# --------------------------------------------------
# 1. INITIAL GAME STATE
# --------------------------------------------------

def test_new_game_starts_in_harbor(session):
    assert session.player.current_room == "harbor"
    assert session.player.health == 10
    assert session.player.coins == 8
    assert session.player.inventory == []
    assert session.player.status == "playing"
    assert session.turn_count == 0


def test_initial_state_preserves_all_items(session, world):
    assert_item_conservation(session, world)


# --------------------------------------------------
# 2. MOVEMENT
# --------------------------------------------------

def test_move_to_valid_room(engine, session):
    result = perform(
        engine,
        session,
        GameAction(type="move", direction="north"),
    )

    assert result.action_results[0].success is True
    assert result.session.player.current_room == "courtyard"


def test_move_through_nonexistent_exit_is_rejected(engine, session):
    result = perform(
        engine,
        session,
        GameAction(type="move", direction="south"),
    )

    assert result.action_results[0].success is False
    assert result.action_results[0].reason == "no_exit"
    assert result.session.player.current_room == "harbor"


def test_locked_archive_door_rejects_player_without_key(
    engine, session
):
    # Harbor -> Courtyard -> Cottage
    first = perform(
        engine,
        session,
        GameAction(type="move", direction="north"),
    )

    second = perform(
        engine,
        first.session,
        GameAction(type="move", direction="north"),
    )

    assert second.session.player.current_room == "cottage"

    # Try entering the archive without the brass key.
    result = perform(
        engine,
        second.session,
        GameAction(type="move", direction="east"),
    )

    assert result.action_results[0].success is False
    assert result.action_results[0].reason == "locked_exit"
    assert result.session.player.current_room == "cottage"


def test_key_auto_unlocks_archive_door(engine, session):
    # Move to cottage.
    result = perform(
        engine,
        session,
        GameAction(type="move", direction="north"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(type="move", direction="north"),
    )

    # Take brass key.
    result = perform(
        engine,
        result.session,
        GameAction(type="take", item_id="brass_key"),
    )

    # Move through the locked door while carrying the key.
    result = perform(
        engine,
        result.session,
        GameAction(type="move", direction="east"),
    )

    assert result.action_results[0].success is True
    assert result.session.player.current_room == "archive"
    assert result.session.flags["brass_door_unlocked"] is True
    assert "brass_key" in result.session.player.inventory


# --------------------------------------------------
# 3. TAKING AND DROPPING ITEMS
# --------------------------------------------------

def test_take_item_from_current_room(engine, session):
    result = perform(
        engine,
        session,
        GameAction(type="take", item_id="rope"),
    )

    assert result.action_results[0].success is True
    assert "rope" in result.session.player.inventory
    assert "rope" not in result.session.room_items["harbor"]


def test_cannot_take_item_from_another_room(engine, session):
    result = perform(
        engine,
        session,
        GameAction(type="take", item_id="wire"),
    )

    assert result.action_results[0].success is False
    assert result.action_results[0].reason == "item_not_here"
    assert "wire" not in result.session.player.inventory


def test_drop_item_returns_it_to_current_room(engine, session):
    result = perform(
        engine,
        session,
        GameAction(type="take", item_id="rope"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(type="drop", item_id="rope"),
    )

    assert result.action_results[0].success is True
    assert "rope" not in result.session.player.inventory
    assert "rope" in result.session.room_items["harbor"]


def test_cannot_drop_item_not_in_inventory(engine, session):
    result = perform(
        engine,
        session,
        GameAction(type="drop", item_id="rope"),
    )

    assert result.action_results[0].success is False
    assert result.action_results[0].reason == "item_not_in_inventory"


# --------------------------------------------------
# 4. ROPE PUZZLE
# --------------------------------------------------

def test_rope_secures_harbor_anchor(engine, session):
    result = perform(
        engine,
        session,
        GameAction(type="take", item_id="rope"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(
            type="use",
            item_id="rope",
            target="harbor_anchor",
        ),
    )

    assert result.action_results[0].success is True
    assert result.session.flags["rope_secured"] is True

    # The rope is retained after this puzzle.
    assert "rope" in result.session.player.inventory


def test_rope_cannot_be_used_on_wrong_target(engine, session):
    result = perform(
        engine,
        session,
        GameAction(type="take", item_id="rope"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(
            type="use",
            item_id="rope",
            target="beacon",
        ),
    )

    assert result.action_results[0].success is False
    assert result.action_results[0].reason == "wrong_target"
    assert result.session.flags["rope_secured"] is False


# --------------------------------------------------
# 5. GENERATOR PUZZLE
# --------------------------------------------------

def test_generator_components_can_be_staged(engine, session):
    # Harbor -> Courtyard
    result = perform(
        engine,
        session,
        GameAction(type="move", direction="north"),
    )

    # Take wire.
    result = perform(
        engine,
        result.session,
        GameAction(type="take", item_id="wire"),
    )

    # Courtyard -> Generator
    result = perform(
        engine,
        result.session,
        GameAction(type="move", direction="west"),
    )

    # Take gear.
    result = perform(
        engine,
        result.session,
        GameAction(type="take", item_id="gear"),
    )

    # Install gear first.
    result = perform(
        engine,
        result.session,
        GameAction(
            type="use",
            item_id="gear",
            target="generator",
        ),
    )

    assert result.action_results[0].success is True
    assert result.session.flags["gear_installed"] is True
    assert result.session.flags["generator_repaired"] is False

    # Install wire second.
    result = perform(
        engine,
        result.session,
        GameAction(
            type="use",
            item_id="wire",
            target="generator",
        ),
    )

    assert result.action_results[0].success is True
    assert result.session.flags["wire_installed"] is True
    assert result.session.flags["generator_repaired"] is True

    # Both components should now be consumed.
    assert "gear" in result.session.consumed_items
    assert "wire" in result.session.consumed_items

    assert "gear" not in result.session.player.inventory
    assert "wire" not in result.session.player.inventory


def test_generator_cannot_be_repaired_without_both_components(
    engine, session
):
    # Move to courtyard.
    result = perform(
        engine,
        session,
        GameAction(type="move", direction="north"),
    )

    # Move to generator.
    result = perform(
        engine,
        result.session,
        GameAction(type="move", direction="west"),
    )

    # Take only the gear.
    result = perform(
        engine,
        result.session,
        GameAction(type="take", item_id="gear"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(
            type="use",
            item_id="gear",
            target="generator",
        ),
    )

    assert result.session.flags["gear_installed"] is True
    assert result.session.flags["generator_repaired"] is False


# --------------------------------------------------
# 6. HEALTH AND HEALING
# --------------------------------------------------

def test_bread_heals_player(engine, session):
    # Reach cottage.
    result = perform(
        engine,
        session,
        GameAction(type="move", direction="north"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(type="move", direction="north"),
    )

    # Take bread.
    result = perform(
        engine,
        result.session,
        GameAction(type="take", item_id="bread"),
    )

    # Simulate damage for this isolated test.
    damaged_session = result.session.model_copy(deep=True)
    damaged_session.player.health = 7

    result = perform(
        engine,
        damaged_session,
        GameAction(type="use", item_id="bread"),
    )

    assert result.action_results[0].success is True
    assert result.session.player.health == 9
    assert "bread" in result.session.consumed_items
    assert "bread" not in result.session.player.inventory


def test_healing_item_is_not_consumed_at_full_health(engine, session):
    # Reach cottage and take bread.
    result = perform(
        engine,
        session,
        GameAction(type="move", direction="north"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(type="move", direction="north"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(type="take", item_id="bread"),
    )

    # Player starts with full health.
    result = perform(
        engine,
        result.session,
        GameAction(type="use", item_id="bread"),
    )

    assert result.action_results[0].success is False
    assert result.action_results[0].reason == "health_full"
    assert result.session.player.health == 10
    assert "bread" in result.session.player.inventory
    assert "bread" not in result.session.consumed_items


# --------------------------------------------------
# 7. CLIFF HAZARD
# --------------------------------------------------

def test_cliff_hazard_damages_player_once(engine, session):
    # Harbor -> Courtyard -> Generator -> Cliff
    result = perform(
        engine,
        session,
        GameAction(type="move", direction="north"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(type="move", direction="west"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(type="move", direction="north"),
    )

    assert result.session.player.current_room == "cliff"
    assert result.session.player.health == 8
    assert result.session.flags["cliff_hazard_triggered"] is True


def test_rope_prevents_cliff_hazard_damage(engine, session):
    # Take and use rope at harbor.
    result = perform(
        engine,
        session,
        GameAction(type="take", item_id="rope"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(
            type="use",
            item_id="rope",
            target="harbor_anchor",
        ),
    )

    # Move to cliff.
    result = perform(
        engine,
        result.session,
        GameAction(type="move", direction="north"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(type="move", direction="west"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(type="move", direction="north"),
    )

    assert result.session.player.current_room == "cliff"
    assert result.session.player.health == 10


# --------------------------------------------------
# 8. SHOP AND TRADING
# --------------------------------------------------

def test_buy_matches_from_marlo(engine, session):
    # Harbor -> Shop
    result = perform(
        engine,
        session,
        GameAction(type="move", direction="east"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(
            type="trade",
            operation="buy",
            item_id="matches",
        ),
    )

    assert result.action_results[0].success is True
    assert result.session.player.coins == 5
    assert "matches" in result.session.player.inventory
    assert "matches" not in result.session.shop_stock


def test_cannot_buy_without_enough_coins(engine, session):
    result = perform(
        engine,
        session,
        GameAction(type="move", direction="east"),
    )

    poor_session = result.session.model_copy(deep=True)
    poor_session.player.coins = 0

    result = perform(
        engine,
        poor_session,
        GameAction(
            type="trade",
            operation="buy",
            item_id="matches",
        ),
    )

    assert result.action_results[0].success is False
    assert result.action_results[0].reason == "insufficient_funds"
    assert result.session.player.coins == 0
    assert "matches" not in result.session.player.inventory
    assert "matches" in result.session.shop_stock


def test_cannot_trade_outside_shop(engine, session):
    result = perform(
        engine,
        session,
        GameAction(
            type="trade",
            operation="buy",
            item_id="matches",
        ),
    )

    assert result.action_results[0].success is False
    assert result.action_results[0].reason == "shopkeeper_not_here"


def test_talk_to_marlo_in_shop(engine, session):
    result = perform(
        engine,
        session,
        GameAction(type="move", direction="east"),
    )

    result = perform(
        engine,
        result.session,
        GameAction(
            type="talk",
            character_id="marlo",
            topic="stock",
        ),
    )

    assert result.action_results[0].success is True
    assert result.session.player.coins == 8
    assert result.session.player.inventory == []


def test_cannot_talk_to_marlo_outside_shop(engine, session):
    result = perform(
        engine,
        session,
        GameAction(
            type="talk",
            character_id="marlo",
        ),
    )

    assert result.action_results[0].success is False
    assert result.action_results[0].reason == "character_not_here"


# --------------------------------------------------
# 9. LOOK AND INVENTORY
# --------------------------------------------------

def test_look_does_not_change_game_state(engine, session):
    before = session.model_dump()

    result = perform(
        engine,
        session,
        GameAction(type="look"),
    )

    assert result.action_results[0].success is True

    after = result.session.model_dump()

    # Gameplay state must remain unchanged.
    assert after["player"] == before["player"]
    assert after["room_items"] == before["room_items"]
    assert after["shop_stock"] == before["shop_stock"]
    assert after["consumed_items"] == before["consumed_items"]
    assert after["flags"] == before["flags"]

    # A submitted action still counts as a turn.
    assert result.session.turn_count == before["turn_count"] + 1


def test_inventory_action_does_not_change_game_state(engine, session):
    before = session.model_dump()

    result = perform(
        engine,
        session,
        GameAction(type="inventory"),
    )

    assert result.action_results[0].success is True

    after = result.session.model_dump()

    # Gameplay state must remain unchanged.
    assert after["player"] == before["player"]
    assert after["room_items"] == before["room_items"]
    assert after["shop_stock"] == before["shop_stock"]
    assert after["consumed_items"] == before["consumed_items"]
    assert after["flags"] == before["flags"]

    # A submitted action still counts as a turn.
    assert result.session.turn_count == before["turn_count"] + 1


# --------------------------------------------------
# 10. MULTI-ACTION TURN BEHAVIOUR
# --------------------------------------------------

def test_turn_stops_after_first_failed_action(engine, session):
    result = engine.execute_turn(
        session,
        [
            GameAction(type="take", item_id="rope"),
            GameAction(type="take", item_id="wire"),
            GameAction(type="move", direction="north"),
        ],
    )

    # First action succeeds.
    assert result.action_results[0].success is True

    # Second action fails because wire is not in harbor.
    assert result.action_results[1].success is False
    assert result.action_results[1].reason == "item_not_here"

    # Third action must not execute.
    assert len(result.action_results) == 2

    # Earlier successful action must remain applied.
    assert "rope" in result.session.player.inventory

    # Player must not have moved north.
    assert result.session.player.current_room == "harbor"


def test_empty_turn_requests_clarification(engine, session):
    before = session.model_dump()

    result = engine.execute_turn(session, [])

    assert result.needs_clarification is True
    assert result.session.model_dump() == before


# --------------------------------------------------
# 11. GAME STATE INVARIANTS
# --------------------------------------------------

def test_item_conservation_after_successful_actions(
    engine, session, world
):
    result = perform(
        engine,
        session,
        GameAction(type="take", item_id="rope"),
    )

    assert result.action_results[0].success is True

    assert_item_conservation(result.session, world)
    validate_game_state(result.session, world)


def test_item_conservation_after_failed_action(
    engine, session, world
):
    result = perform(
        engine,
        session,
        GameAction(type="take", item_id="wire"),
    )

    assert result.action_results[0].success is False

    assert_item_conservation(result.session, world)
    validate_game_state(result.session, world)


def test_complete_gameplay_walkthrough(engine, session):
    """Verify that a player can complete The Last Light."""

    current = session

    def act(action_type, **kwargs):
        nonlocal current

        action = GameAction(type=action_type, **kwargs)
        result = perform(engine, current, action)

        # Every action in this successful walkthrough must succeed.
        assert result.action_results[0].success is True, (
            f"Action failed: {action_type}, "
            f"arguments={kwargs}, "
            f"reason={result.action_results[0].reason}, "
            f"message={result.action_results[0].message}"
        )

        current = result.session
        return result

    # --------------------------------------------------
    # PHASE 1: Secure the rope at the harbor
    # --------------------------------------------------

    act("take", item_id="rope")
    act("use", item_id="rope", target="harbor_anchor")

    assert current.flags["rope_secured"] is True

    # Drop the rope to free an inventory slot.
    act("drop", item_id="rope")

    # --------------------------------------------------
    # PHASE 2: Collect keys and generator components
    # --------------------------------------------------

    act("move", direction="north")  # Harbor -> Courtyard
    act("take", item_id="wire")

    act("move", direction="north")  # Courtyard -> Cottage
    act("take", item_id="brass_key")

    # The brass key automatically unlocks the archive door.
    act("move", direction="east")   # Cottage -> Archive

    assert current.flags["brass_door_unlocked"] is True

    act("take", item_id="oil_flask")
    act("take", item_id="iron_key")

    act("move", direction="west")   # Archive -> Cottage
    act("move", direction="south")  # Cottage -> Courtyard
    act("move", direction="west")   # Courtyard -> Generator

    act("take", item_id="gear")

    # --------------------------------------------------
    # PHASE 3: Repair the generator
    # --------------------------------------------------

    act("use", item_id="gear", target="generator")
    act("use", item_id="wire", target="generator")

    assert current.flags["generator_repaired"] is True

    # Both components should have been consumed.
    assert "gear" in current.consumed_items
    assert "wire" in current.consumed_items

    # --------------------------------------------------
    # PHASE 4: Purchase matches from Marlo
    # --------------------------------------------------

    act("move", direction="east")   # Generator -> Courtyard
    act("move", direction="south")  # Courtyard -> Harbor
    act("move", direction="east")   # Harbor -> Shop

    act(
        "trade",
        operation="buy",
        item_id="matches",
    )

    assert current.player.coins == 5
    assert "matches" in current.player.inventory

    # --------------------------------------------------
    # PHASE 5: Reach the lighthouse
    # --------------------------------------------------

    act("move", direction="west")   # Shop -> Harbor
    act("move", direction="north")  # Harbor -> Courtyard
    act("move", direction="west")   # Courtyard -> Generator
    act("move", direction="north")  # Generator -> Cliff

    # The secured rope prevents cliff damage.
    assert current.player.health == 10
    assert current.flags["cliff_hazard_triggered"] is True

    act("take", item_id="spare_bulb")

    # The iron key automatically unlocks the lantern door.
    act("move", direction="east")   # Cliff -> Lantern

    assert current.flags["iron_door_unlocked"] is True

    # --------------------------------------------------
    # PHASE 6: Restore the lighthouse beacon
    # --------------------------------------------------

    act("use", item_id="spare_bulb", target="beacon")
    assert current.flags["bulb_installed"] is True

    act("use", item_id="oil_flask", target="beacon")
    assert current.flags["beacon_fueled"] is True

    act("use", item_id="matches", target="beacon")
    assert current.flags["beacon_lit"] is True

    # --------------------------------------------------
    # PHASE 7: Verify victory
    # --------------------------------------------------

    assert current.player.current_room == "lantern"
    assert current.player.status == "won"
    assert current.player.health == 10
    assert current.player.coins == 5

    for item_id in [
        "gear",
        "wire",
        "spare_bulb",
        "oil_flask",
        "matches",
    ]:
        assert item_id in current.consumed_items

    # Verify the global item-conservation invariant.
    validate_game_state(current, engine.world)

    # --------------------------------------------------
    # PHASE 8: Verify terminal-state immutability
    # --------------------------------------------------

    before = current.model_dump()

    result = perform(
        engine,
        current,
        GameAction(type="move", direction="west"),
    )

    assert result.action_results[0].success is False
    assert result.action_results[0].reason == "game_over"

    # No field, including turn_count, should change.
    assert result.session.model_dump() == before


def test_player_loses_when_cliff_hazard_reduces_health_to_zero(
    engine,
    session,
):
    # Set up the player at the generator with only 2 health.
    session.player.current_room = "generator"
    session.player.health = 2

    result = perform(
        engine,
        session,
        GameAction(type="move", direction="north"),
    )

    assert result.action_results[0].success is True

    lost_session = result.session

    assert lost_session.player.current_room == "cliff"
    assert lost_session.player.health == 0
    assert lost_session.player.status == "lost"
    assert lost_session.flags["cliff_hazard_triggered"] is True

    # Verify that the game cannot continue after losing.
    before = lost_session.model_dump()

    next_result = perform(
        engine,
        lost_session,
        GameAction(type="move", direction="south"),
    )

    assert next_result.action_results[0].success is False
    assert next_result.action_results[0].reason == "game_over"

    assert next_result.session.model_dump() == before

def test_parser_context_contains_current_game_information(
    engine,
    session,
):
    context = build_parser_context(engine.world, session)

    assert context["current_room"]["id"] == "harbor"
    assert context["health"] == 10
    assert context["coins"] == 8

    visible_item_ids = [
        item["id"]
        for item in context["visible_items"]
    ]

    assert "rope" in visible_item_ids
    assert "lantern" in visible_item_ids

    assert context["inventory"] == []

    assert "north" in context["exits"]
    assert "east" in context["exits"]

def test_trade_rejects_unknown_item_with_stable_reason(engine, session):
    session = perform(
        engine, session, GameAction(type="move", direction="east")
    ).session
    result = perform(
        engine,
        session,
        GameAction(type="trade", operation="buy", item_id="unknown_item"),
    )
    assert result.action_results[0].success is False
    assert result.action_results[0].reason == "invalid_arguments"
