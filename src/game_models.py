from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.world_loader import WorldConfig


# --------------------------------------------------
# 1. BASE MODEL
# --------------------------------------------------

class StrictModel(BaseModel):

    model_config = ConfigDict(extra="forbid")


# --------------------------------------------------
# 2. PLAYER MODEL
# --------------------------------------------------

class PlayerState(StrictModel):

    current_room: str

    health: int = Field(ge=0)

    coins: int = Field(ge=0)

    inventory: list[str] = Field(default_factory=list)

    status: Literal["playing", "won", "lost"] = "playing"


# --------------------------------------------------
# 3. GAME SESSION MODEL
# --------------------------------------------------

class GameSession(StrictModel):

    session_id: str

    player: PlayerState

    # Items currently present in each room.
    room_items: dict[str, list[str]] = Field(
        default_factory=dict
    )

    # Items currently available for purchase.
    shop_stock: list[str] = Field(
        default_factory=list
    )

    # Items permanently consumed by puzzles or other effects.
    consumed_items: list[str] = Field(
        default_factory=list
    )

    # Puzzle, door and hazard flags.
    flags: dict[str, bool] = Field(
        default_factory=dict
    )

    # Number of completed player turns.
    turn_count: int = 0

    # Session creation timestamp.
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


# --------------------------------------------------
# 4. CREATE A NEW GAME SESSION
# --------------------------------------------------

def create_game_session(
    world: WorldConfig,
    session_id: str
) -> GameSession:

    # Copy initial item placements from the world configuration.
    room_items = {
        room_id: []
        for room_id in world.rooms
    }

    shop_stock = []

    for item_id, item in world.items.items():

        location = item.initial_location

        if location.room is not None:

            room_items[location.room].append(item_id)

        elif location.shop_stock is True:

            shop_stock.append(item_id)

    # Create the initial player.
    player = PlayerState(
        current_room=world.starting_state.room,
        health=world.starting_state.health,
        coins=world.starting_state.coins,
        inventory=list(world.starting_state.inventory),
        status=world.starting_state.status
    )

    # Assemble the complete session.
    session = GameSession(
        session_id=session_id,
        player=player,
        room_items=room_items,
        shop_stock=shop_stock,
        consumed_items=[],
        flags=world.initial_flags(),
        turn_count=0
    )

    # Never create a session without validating it.
    validate_game_state(session, world)

    return session


# --------------------------------------------------
# 5. VALIDATE THE GAME STATE
# --------------------------------------------------

def validate_game_state(
    session: GameSession,
    world: WorldConfig
) -> None:

    player = session.player

    known_items = set(world.items.keys())

    # ----------------------------------------------
    # Validate player location.
    # ----------------------------------------------

    if player.current_room not in world.rooms:

        raise ValueError(
            f"Player is in an unknown room: {player.current_room}"
        )

    # ----------------------------------------------
    # Validate health.
    # ----------------------------------------------

    if not (
        world.limits.health_min
        <= player.health
        <= world.limits.health_max
    ):

        raise ValueError(
            "Player health is outside configured limits"
        )

    # ----------------------------------------------
    # Validate inventory capacity.
    # ----------------------------------------------

    if len(player.inventory) > world.limits.inventory_capacity:

        raise ValueError(
            "Player inventory exceeds maximum capacity"
        )

    # ----------------------------------------------
    # Validate player inventory items.
    # ----------------------------------------------

    if len(player.inventory) != len(set(player.inventory)):

        raise ValueError(
            "Duplicate items found in player inventory"
        )

    # ----------------------------------------------
    # Validate room item references.
    # ----------------------------------------------

    for room_id, items in session.room_items.items():

        if room_id not in world.rooms:

            raise ValueError(
                f"Unknown room in game state: {room_id}"
            )

        if len(items) != len(set(items)):

            raise ValueError(
                f"Duplicate items found in room: {room_id}"
            )

    # ----------------------------------------------
    # Validate item references.
    # ----------------------------------------------

    all_locations = []

    all_locations.extend(player.inventory)

    all_locations.extend(session.shop_stock)

    all_locations.extend(session.consumed_items)

    for items in session.room_items.values():

        all_locations.extend(items)

    for item_id in all_locations:

        if item_id not in known_items:

            raise ValueError(
                f"Unknown item found in game state: {item_id}"
            )

    # ----------------------------------------------
    # ITEM CONSERVATION INVARIANT
    # ----------------------------------------------

    if len(all_locations) != len(set(all_locations)):

        raise ValueError(
            "Item duplication detected across game state"
        )

    if set(all_locations) != known_items:

        missing_items = known_items - set(all_locations)

        raise ValueError(
            f"Items missing from game state: {missing_items}"
        )

    # ----------------------------------------------
    # Validate shop stock.
    # ----------------------------------------------

    for item_id in session.shop_stock:

        if item_id not in world.shop.stock:

            raise ValueError(
                f"Item '{item_id}' is not valid shop stock"
            )

    # ----------------------------------------------
    # Validate game flags.
    # ----------------------------------------------

    expected_flags = set(world.initial_flags().keys())

    actual_flags = set(session.flags.keys())

    if actual_flags != expected_flags:

        raise ValueError(
            "Game flags do not match expected world flags"
        )

    # ----------------------------------------------
    # Validate turn count.
    # ----------------------------------------------

    if session.turn_count < 0:

        raise ValueError(
            "Turn count cannot be negative"
        )

    # ----------------------------------------------
    # Validate coins.
    # ----------------------------------------------

    if player.coins < 0:

        raise ValueError(
            "Player coins cannot be negative"
        )