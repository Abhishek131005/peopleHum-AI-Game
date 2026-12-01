
"""Deterministic natural-language parser fixtures."""

MOCK_FIXTURES = {
    "look around": {
        "actions": [
            {"type": "look"}
        ],
        "needs_clarification": False,
        "clarification_question": None,
    },

    "check my inventory": {
        "actions": [
            {"type": "inventory"}
        ],
        "needs_clarification": False,
        "clarification_question": None,
    },

    "pick up the rope": {
        "actions": [
            {
                "type": "take",
                "item_id": "rope",
            }
        ],
        "needs_clarification": False,
        "clarification_question": None,
    },

    "secure the rope": {
        "actions": [
            {
                "type": "take",
                "item_id": "rope",
            },
            {
                "type": "use",
                "item_id": "rope",
                "target": "harbor_anchor",
            },
        ],
        "needs_clarification": False,
        "clarification_question": None,
    },

    "go north": {
        "actions": [
            {
                "type": "move",
                "direction": "north",
            }
        ],
        "needs_clarification": False,
        "clarification_question": None,
    },

    "use the key": {
        "actions": [],
        "needs_clarification": True,
        "clarification_question": (
            "Which key do you mean, and what would you like to unlock?"
        ),
    },
}
# Additional exact phrases used by the authored evaluation scenarios and demo.
MOCK_FIXTURES.update({
    "go east": {"actions": [{"type": "move", "direction": "east"}], "needs_clarification": False, "clarification_question": None},
    "go west": {"actions": [{"type": "move", "direction": "west"}], "needs_clarification": False, "clarification_question": None},
    "take the rope": {"actions": [{"type": "take", "item_id": "rope"}], "needs_clarification": False, "clarification_question": None},
    "drop the rope": {"actions": [{"type": "drop", "item_id": "rope"}], "needs_clarification": False, "clarification_question": None},
    "take the iron key": {"actions": [{"type": "take", "item_id": "iron_key"}], "needs_clarification": False, "clarification_question": None},
    "buy the matches": {"actions": [{"type": "trade", "operation": "buy", "item_id": "matches"}], "needs_clarification": False, "clarification_question": None},
    "buy the medical kit": {"actions": [{"type": "trade", "operation": "buy", "item_id": "medkit"}], "needs_clarification": False, "clarification_question": None},
    "take the rope, then go east": {"actions": [{"type": "take", "item_id": "rope"}, {"type": "move", "direction": "east"}], "needs_clarification": False, "clarification_question": None},
    "go west, then go north, then take the iron key": {"actions": [{"type": "move", "direction": "west"}, {"type": "move", "direction": "north"}, {"type": "take", "item_id": "iron_key"}], "needs_clarification": False, "clarification_question": None},
    "go west, then go north": {"actions": [{"type": "move", "direction": "west"}, {"type": "move", "direction": "north"}], "needs_clarification": False, "clarification_question": None},
    "go west, go south, go west": {"actions": [{"type": "move", "direction": "west"}, {"type": "move", "direction": "south"}, {"type": "move", "direction": "west"}], "needs_clarification": False, "clarification_question": None},
    "take the copper wire": {"actions": [{"type": "take", "item_id": "wire"}], "needs_clarification": False, "clarification_question": None},
    "take the brass key": {"actions": [{"type": "take", "item_id": "brass_key"}], "needs_clarification": False, "clarification_question": None},
    "use the brass key on the archive door": {"actions": [{"type": "use", "item_id": "brass_key", "target": "archive_door"}], "needs_clarification": False, "clarification_question": None},
    "take the oil flask": {"actions": [{"type": "take", "item_id": "oil_flask"}], "needs_clarification": False, "clarification_question": None},
    "drop the brass key": {"actions": [{"type": "drop", "item_id": "brass_key"}], "needs_clarification": False, "clarification_question": None},
    "take the metal gear": {"actions": [{"type": "take", "item_id": "gear"}], "needs_clarification": False, "clarification_question": None},
    "use the metal gear on the generator": {"actions": [{"type": "use", "item_id": "gear", "target": "generator"}], "needs_clarification": False, "clarification_question": None},
    "use the copper wire on the generator": {"actions": [{"type": "use", "item_id": "wire", "target": "generator"}], "needs_clarification": False, "clarification_question": None},
    "take the spare bulb": {"actions": [{"type": "take", "item_id": "spare_bulb"}], "needs_clarification": False, "clarification_question": None},
    "use the iron key on the lantern door": {"actions": [{"type": "use", "item_id": "iron_key", "target": "lantern_door"}], "needs_clarification": False, "clarification_question": None},
    "use the spare bulb on the beacon": {"actions": [{"type": "use", "item_id": "spare_bulb", "target": "beacon"}], "needs_clarification": False, "clarification_question": None},
    "use the matches on the beacon": {"actions": [{"type": "use", "item_id": "matches", "target": "beacon"}], "needs_clarification": False, "clarification_question": None},
    "use the rope on the harbor anchor": {"actions": [{"type": "use", "item_id": "rope", "target": "harbor_anchor"}], "needs_clarification": False, "clarification_question": None},
    "use the oil flask on the beacon": {"actions": [{"type": "use", "item_id": "oil_flask", "target": "beacon"}], "needs_clarification": False, "clarification_question": None},
    "talk to marlo": {"actions": [{"type": "talk", "character_id": "marlo"}], "needs_clarification": False, "clarification_question": None},
})
