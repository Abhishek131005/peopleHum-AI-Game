
"""Structured action models for The Last Light."""

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


Direction = Literal["north", "south", "east", "west"]

ActionType = Literal[
    "move",
    "take",
    "drop",
    "use",
    "talk",
    "trade",
    "look",
    "inventory",
]

TradeOperation = Literal["buy", "sell"]


class StrictModel(BaseModel):
    """Reject unexpected fields."""

    model_config = ConfigDict(extra="forbid")


class GameAction(StrictModel):
    """One structured action proposed by the player or parser."""

    type: ActionType

    direction: Direction | None = None
    item_id: str | None = None
    target: str | None = None
    character_id: str | None = None
    topic: str | None = None
    operation: TradeOperation | None = None

    @field_validator(
        "item_id",
        "target",
        "character_id",
        "topic",
        mode="before",
    )
    @classmethod
    def normalize_identifiers(cls, value):
        if value is None:
            return value

        if not isinstance(value, str):
            raise ValueError("Identifiers must be strings.")

        value = value.strip().lower()

        if not value:
            raise ValueError("Identifiers cannot be empty.")

        return value

    @model_validator(mode="after")
    def validate_action_fields(self):

        required_fields = {
            "move": {"direction"},
            "take": {"item_id"},
            "drop": {"item_id"},
            "use": {"item_id"},
            "talk": {"character_id"},
            "trade": {"operation", "item_id"},
            "look": set(),
            "inventory": set(),
        }

        allowed_fields = {
            "move": {"direction"},
            "take": {"item_id"},
            "drop": {"item_id"},
            "use": {"item_id", "target"},
            "talk": {"character_id", "topic"},
            "trade": {"operation", "item_id"},
            "look": {"target"},
            "inventory": set(),
        }

        values = {
            "direction": self.direction,
            "item_id": self.item_id,
            "target": self.target,
            "character_id": self.character_id,
            "topic": self.topic,
            "operation": self.operation,
        }

        provided_fields = {
            name
            for name, value in values.items()
            if value is not None
        }

        required = required_fields[self.type]
        allowed = allowed_fields[self.type]

        missing = required - provided_fields
        unexpected = provided_fields - allowed

        if missing:
            raise ValueError(
                f"Action '{self.type}' is missing required fields: "
                f"{', '.join(sorted(missing))}."
            )

        if unexpected:
            raise ValueError(
                f"Action '{self.type}' does not accept these fields: "
                f"{', '.join(sorted(unexpected))}."
            )

        return self


class ActionBatch(StrictModel):
    """An ordered sequence of actions in one player turn."""

    actions: list[GameAction] = Field(
        min_length=1,
        max_length=10,
    )