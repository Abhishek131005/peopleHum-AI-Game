from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator


# --------------------------------------------------
# 1. BASE MODEL
# --------------------------------------------------

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --------------------------------------------------
# 2. GAME CONFIGURATION MODELS
# --------------------------------------------------

class GameInfo(StrictModel):
    id: str
    title: str
    version: str


class StartingState(StrictModel):
    room: str
    health: int
    coins: int
    inventory: list[str] = Field(default_factory=list)
    status: str = "playing"


class Limits(StrictModel):
    inventory_capacity: int
    health_min: int
    health_max: int


class Room(StrictModel):
    name: str
    description: str
    items: list[str] = Field(default_factory=list)
    exits: dict[str, str] = Field(default_factory=dict)
    features: list[str] = Field(default_factory=list)


class Door(StrictModel):
    from_room: str = Field(alias="from")
    direction: str
    to: str
    key: str
    flag: str
    use_target: str


class InitialLocation(StrictModel):
    room: str | None = None
    shop_stock: bool | None = None


class Item(StrictModel):
    name: str
    portable: bool
    initial_location: InitialLocation
    buy_price: int | None = None
    sell_value: int = 0
    effect: dict[str, int] | None = None


class Shop(StrictModel):
    keeper_id: str
    stock: list[str]
    buyback: bool = False


class Puzzle(StrictModel):
    room: str
    item: str | None = None
    target: str | None = None
    requires_items: list[str] = Field(default_factory=list)
    requires_flags: list[str] = Field(default_factory=list)
    sets_flag: str
    consume_item: bool = False
    consume_items: bool = False


class Hazard(StrictModel):
    room: str
    trigger: str
    requires_flags: list[str] = Field(default_factory=list)
    damage_if_missing: int
    once_flag: str


class WinCondition(StrictModel):
    room: str
    requires_flags: list[str]


class LossCondition(StrictModel):
    health_at_or_below: int


# --------------------------------------------------
# 3. COMPLETE WORLD MODEL
# --------------------------------------------------

class WorldConfig(StrictModel):
    game: GameInfo
    starting_state: StartingState
    limits: Limits
    rooms: dict[str, Room]
    doors: dict[str, Door]
    items: dict[str, Item]
    shop: Shop
    puzzles: dict[str, Puzzle]
    hazards: dict[str, Hazard]
    win: WinCondition
    loss: LossCondition

    # --------------------------------------------------
    # 4. SEMANTIC VALIDATION
    # --------------------------------------------------

    @model_validator(mode="after")
    def validate_world(self):

        room_ids = set(self.rooms.keys())
        item_ids = set(self.items.keys())

        # Validate game limits
        if self.limits.inventory_capacity < 1:
            raise ValueError("Inventory capacity must be at least 1")

        if self.limits.health_min >= self.limits.health_max:
            raise ValueError("Invalid health limits")

        if not (
            self.limits.health_min
            <= self.starting_state.health
            <= self.limits.health_max
        ):
            raise ValueError("Starting health is outside allowed limits")

        if self.starting_state.coins < 0:
            raise ValueError("Starting coins cannot be negative")

        if self.starting_state.status != "playing":
            raise ValueError("Initial status must be playing")

        if self.starting_state.room not in room_ids:
            raise ValueError("Starting room does not exist")

        if len(self.starting_state.inventory) > self.limits.inventory_capacity:
            raise ValueError("Starting inventory exceeds capacity")

        # Validate room exits and room item references
        for room_id, room in self.rooms.items():

            if len(room.items) != len(set(room.items)):
                raise ValueError(
                    f"Duplicate item listed in room '{room_id}'"
                )

            for direction, destination in room.exits.items():
                if destination not in room_ids:
                    raise ValueError(
                        f"Unknown exit destination: {room_id} -> {destination}"
                    )

            for item_id in room.items:
                if item_id not in item_ids:
                    raise ValueError(
                        f"Room '{room_id}' references unknown item '{item_id}'"
                    )

        # Validate item initial locations
        room_placements = {}

        for room_id, room in self.rooms.items():
            for item_id in room.items:
                room_placements.setdefault(item_id, []).append(room_id)

        for item_id, item in self.items.items():

            location = item.initial_location

            has_room = location.room is not None
            in_shop = location.shop_stock is True

            if has_room == in_shop:
                raise ValueError(
                    f"Item '{item_id}' must have exactly one initial location"
                )

            if has_room:
                if location.room not in room_ids:
                    raise ValueError(
                        f"Item '{item_id}' starts in an unknown room"
                    )

                placements = room_placements.get(item_id, [])

                if placements != [location.room]:
                    raise ValueError(
                        f"Item '{item_id}' has inconsistent room placement"
                    )

            else:
                if room_placements.get(item_id):
                    raise ValueError(
                        f"Shop item '{item_id}' is also placed in a room"
                    )

        # Every item must be declared in exactly one room or shop stock
        for item_id in item_ids:
            room_count = len(room_placements.get(item_id, []))
            shop_count = int(
                self.items[item_id].initial_location.shop_stock is True
            )

            if room_count + shop_count != 1:
                raise ValueError(
                    f"Item '{item_id}' does not have exactly one initial location"
                )

        # Validate starting inventory
        for item_id in self.starting_state.inventory:
            if item_id not in item_ids:
                raise ValueError(
                    f"Unknown item in starting inventory: '{item_id}'"
                )

        # Validate doors
        for door_id, door in self.doors.items():

            if door.from_room not in room_ids or door.to not in room_ids:
                raise ValueError(
                    f"Door '{door_id}' references an unknown room"
                )

            actual_exit = self.rooms[door.from_room].exits.get(
                door.direction
            )

            if actual_exit != door.to:
                raise ValueError(
                    f"Door '{door_id}' does not match its room exit"
                )

            if door.key not in item_ids:
                raise ValueError(
                    f"Door '{door_id}' references an unknown key"
                )

        # Validate shop
        if len(self.shop.stock) != len(set(self.shop.stock)):
            raise ValueError("Duplicate item in shop stock")

        for item_id in self.shop.stock:
            if item_id not in item_ids:
                raise ValueError(
                    f"Shop references unknown item '{item_id}'"
                )

            if self.items[item_id].initial_location.shop_stock is not True:
                raise ValueError(
                    f"Shop item '{item_id}' is not declared as shop stock"
                )

        # Validate puzzles
        for puzzle_id, puzzle in self.puzzles.items():

            if puzzle.room not in room_ids:
                raise ValueError(
                    f"Puzzle '{puzzle_id}' references an unknown room"
                )

            required_items = list(puzzle.requires_items)

            if puzzle.item:
                required_items.append(puzzle.item)

            for item_id in required_items:
                if item_id not in item_ids:
                    raise ValueError(
                        f"Puzzle '{puzzle_id}' references unknown item '{item_id}'"
                    )

        # Validate hazards
        for hazard_id, hazard in self.hazards.items():

            if hazard.room not in room_ids:
                raise ValueError(
                    f"Hazard '{hazard_id}' references an unknown room"
                )

            if hazard.damage_if_missing < 0:
                raise ValueError(
                    f"Hazard '{hazard_id}' has negative damage"
                )

        # Validate win and loss conditions
        if self.win.room not in room_ids:
            raise ValueError("Win condition references an unknown room")

        if self.loss.health_at_or_below < self.limits.health_min:
            raise ValueError("Invalid loss health threshold")

        # Validate this designed world's expected size
        expected_counts = {
            "rooms": 8,
            "items": 12,
            "doors": 2
        }

        actual_counts = {
            "rooms": len(self.rooms),
            "items": len(self.items),
            "doors": len(self.doors)
        }

        for section, expected in expected_counts.items():
            actual = actual_counts[section]

            if actual != expected:
                raise ValueError(
                    f"Expected {expected} {section}, found {actual}"
                )

        return self

    # --------------------------------------------------
    # 5. INITIALIZE ALL GAME FLAGS
    # --------------------------------------------------

    
    def initial_flags(self):

        flags = set()

        # Door flags
        for door in self.doors.values():
            flags.add(door.flag)

        # Puzzle flags and prerequisites
        for puzzle in self.puzzles.values():

            flags.add(puzzle.sets_flag)
            flags.update(puzzle.requires_flags)

            # Multi-item puzzles need individual staging flags.
            for item_id in puzzle.requires_items:
                flags.add(f"{item_id}_installed")

        # Hazard flags
        for hazard in self.hazards.values():

            flags.add(hazard.once_flag)
            flags.update(hazard.requires_flags)

        # Victory prerequisites
        flags.update(self.win.requires_flags)

        return {
            flag: False
            for flag in sorted(flags)
        }



# --------------------------------------------------
# 6. CUSTOM ERROR
# --------------------------------------------------

class WorldConfigError(Exception):
    pass


# --------------------------------------------------
# 7. YAML LOADER FUNCTION
# --------------------------------------------------

def load_world(path: str | Path) -> WorldConfig:

    world_path = Path(path)

    if not world_path.is_file():
        raise WorldConfigError(
            f"World file not found: {world_path}"
        )

    try:
        with world_path.open("r", encoding="utf-8") as file:
            raw_data: Any = yaml.safe_load(file)

    except yaml.YAMLError as error:
        raise WorldConfigError(
            f"Invalid YAML: {error}"
        ) from error

    except OSError as error:
        raise WorldConfigError(
            f"Unable to read world file: {error}"
        ) from error

    if not isinstance(raw_data, dict):
        raise WorldConfigError(
            "World YAML must contain a dictionary at its root"
        )

    try:
        return WorldConfig.model_validate(raw_data)

    except ValidationError as error:
        raise WorldConfigError(
            f"World validation failed:\n{error}"
        ) from error

    except ValueError as error:
        raise WorldConfigError(
            f"World validation failed: {error}"
        ) from error


# --------------------------------------------------
# 8. COMMAND-LINE EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "world_file",
        help="Path to world.yaml"
    )

    args = parser.parse_args()

    world = load_world(args.world_file)

    print("\nWORLD LOADED SUCCESSFULLY")
    print("-------------------------")

    print("Game:", world.game.title)
    print("Rooms:", len(world.rooms))
    print("Items:", len(world.items))
    print("Doors:", len(world.doors))
    print("Starting room:", world.starting_state.room)

    print("\nINITIAL FLAGS")

    for flag, value in world.initial_flags().items():
        print(f"{flag}: {value}")