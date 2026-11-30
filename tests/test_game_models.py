
from pathlib import Path

import pytest

from src.world_loader import load_world
from src.game_models import (
    create_game_session,
    validate_game_state
)


WORLD_FILE = Path("last_light_spec/world.yaml")


@pytest.fixture
def world():

    return load_world(WORLD_FILE)


@pytest.fixture
def session(world):

    return create_game_session(
        world,
        "test_session_001"
    )


# Test 1: Create a new session.

def test_create_game_session(world, session):

    assert session.session_id == "test_session_001"

    assert session.player.current_room == "harbor"

    assert session.player.health == 10

    assert session.player.coins == 8

    assert session.player.status == "playing"


# Test 2: Starting inventory is empty.

def test_initial_inventory_is_empty(session):

    assert session.player.inventory == []


# Test 3: Check initial room items.

def test_initial_room_items(session):

    assert "rope" in session.room_items["harbor"]

    assert "lantern" in session.room_items["harbor"]


# Test 4: Check shop stock.

def test_initial_shop_stock(session):

    assert "matches" in session.shop_stock

    assert "medkit" in session.shop_stock


# Test 5: Check all flags.

def test_initial_flags_are_false(session):

    assert all(
        value is False
        for value in session.flags.values()
    )


# Test 6: Verify item conservation.

def test_item_conservation(world, session):

    validate_game_state(session, world)


# Test 7: Reject excessive inventory.

def test_inventory_capacity(world, session):

    session.player.inventory = [
        "rope",
        "lantern",
        "wire",
        "brass_key",
        "bread",
        "gear"
    ]

    with pytest.raises(ValueError):

        validate_game_state(session, world)


# Test 8: Reject duplicate items.

def test_duplicate_item_detection(world, session):

    session.player.inventory = ["rope"]

    with pytest.raises(ValueError):

        validate_game_state(session, world)


# Test 9: Reject missing items.

def test_missing_item_detection(world, session):

    session.room_items["harbor"].remove("rope")

    with pytest.raises(ValueError):

        validate_game_state(session, world)


# Test 10: Reject invalid player location.

def test_invalid_player_location(world, session):

    session.player.current_room = "unknown_room"

    with pytest.raises(ValueError):

        validate_game_state(session, world)