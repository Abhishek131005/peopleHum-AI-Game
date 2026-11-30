
"""Structured action models for The Last Light."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


Direction = Literal["north", "south", "east", "west"]

ActionType = Literal[
    "move",
    "take",
    "drop",
    "use",
    "talk",
    "buy",
    "sell",
    "look",
    "inventory",
    "help",
]


class StrictModel(BaseModel):
    """Base model that rejects unexpected fields."""

    model_config = ConfigDict(extra="forbid")


class GameAction(StrictModel):
    """
    Represents one structured player action.

    Only the fields relevant to the selected action type
    should be supplied.
    """

    type: ActionType

    direction: Direction | None = None
    item_id: str | None = None
    target: str | None = None
    character_id: str | None = None
    quantity: int | None = Field(default=None, ge=1)

    @field_validator(
        "item_id",
        "target",
        "character_id",
        mode="before",
    )
    @classmethod
    def normalize_identifiers(cls, value):
        """Remove surrounding spaces and normalize identifiers."""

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
        """Ensure each action has exactly the information it needs."""

        required_fields = {
            "move": {"direction"},
            "take": {"item_id"},
            "drop": {"item_id"},
            "use": {"item_id", "target"},
            "talk": {"character_id"},
            "buy": {"item_id"},
            "sell": {"item_id"},
            "look": set(),
            "inventory": set(),
            "help": set(),
        }

        allowed_fields = {
            "move": {"direction"},
            "take": {"item_id"},
            "drop": {"item_id"},
            "use": {"item_id", "target"},
            "talk": {"character_id"},
            "buy": {"item_id", "quantity"},
            "sell": {"item_id", "quantity"},
            "look": set(),
            "inventory": set(),
            "help": set(),
        }

        values = {
            "direction": self.direction,
            "item_id": self.item_id,
            "target": self.target,
            "character_id": self.character_id,
        }

        provided_fields = {
            field_name
            for field_name, value in values.items()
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

        if self.type not in {"buy", "sell"} and self.quantity is not None:
            raise ValueError(
                f"Action '{self.type}' does not accept a quantity."
            )

        if self.type in {"buy", "sell"} and self.quantity is None:
            self.quantity = 1

        return self


class ActionBatch(StrictModel):
    """Represents an ordered sequence of player actions."""

    actions: list[GameAction] = Field(min_length=1, max_length=10)