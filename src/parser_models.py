
"""Structured response models for the AI parser."""

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.actions import GameAction


class ParsedTurn(BaseModel):
    """
    Represents the structured interpretation of one
    natural-language player instruction.
    """

    model_config = ConfigDict(extra="forbid")

    actions: list[GameAction] = Field(default_factory=list, max_length=10)

    needs_clarification: bool = False

    clarification_question: str | None = None

    @model_validator(mode="after")
    def validate_clarification(self):
        # An ambiguous instruction must not contain actions.
        if self.needs_clarification:
            if self.actions:
                raise ValueError(
                    "Clarification responses cannot contain actions."
                )

            if not self.clarification_question:
                raise ValueError(
                    "A clarification question is required."
                )

        else:
            if not self.actions:
                raise ValueError(
                    "A response must contain actions or request clarification."
                )

            if self.clarification_question is not None:
                raise ValueError(
                    "Clarification question must be None "
                    "when clarification is not required."
                )

        return self