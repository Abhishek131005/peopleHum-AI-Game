
"""Deterministic game engine for The Last Light."""

from dataclasses import dataclass
from typing import Optional

from src.actions import ActionBatch, GameAction
from src.game_models import (
    GameSession,
    validate_game_state,
)
from src.world_loader import WorldConfig


# ==================================================
# 1. RESULT MODELS
# ==================================================


@dataclass
class ActionResult:
    """Result of executing one action."""

    action: Optional[GameAction]
    success: bool
    message: str
    reason: Optional[str] = None
    state_changed: bool = False


@dataclass
class TurnResult:
    """Result of executing one complete player turn."""

    session: GameSession
    action_results: list[ActionResult]
    completed: bool
    needs_clarification: bool = False


# ==================================================
# 2. CUSTOM ACTION REJECTION
# ==================================================


class ActionRejected(Exception):
    """Raised when an action violates a game rule."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        self.message = message
        super().__init__(message)


# ==================================================
# 3. GAME ENGINE
# ==================================================


class GameEngine:
    """Execute and validate deterministic game actions."""

    def __init__(self, world: WorldConfig):

        self.world = world

    # --------------------------------------------------
    # PUBLIC METHOD: EXECUTE ONE ACTION
    # --------------------------------------------------

    def execute_action(
        self,
        session: GameSession,
        action: GameAction,
    ) -> TurnResult:

        return self.execute_turn(
            session,
            [action],
        )

    # --------------------------------------------------
    # PUBLIC METHOD: EXECUTE A COMPLETE TURN
    # --------------------------------------------------

    def execute_turn(
        self,
        session: GameSession,
        actions: ActionBatch | list[GameAction] | None,
    ) -> TurnResult:

        original = session.model_copy(deep=True)

        # No actions means clarification or an empty request.
        if actions is None:
            return TurnResult(
                session=original,
                action_results=[],
                completed=False,
                needs_clarification=True,
            )

        if isinstance(actions, ActionBatch):
            action_list = actions.actions
        else:
            action_list = actions

        if not action_list:
            return TurnResult(
                session=original,
                action_results=[],
                completed=False,
                needs_clarification=True,
            )

        if len(action_list) > 10:
            raise ValueError("A turn cannot contain more than 10 actions.")

        # A finished game cannot be changed.
        if original.player.status != "playing":

            result = ActionResult(
                action=None,
                success=False,
                reason="game_over",
                message="The game has already ended.",
            )

            return TurnResult(
                session=original,
                action_results=[result],
                completed=True,
            )

        working = original.model_copy(deep=True)
        results = []

        # Execute actions in their exact submitted order.
        for action in action_list:

            candidate = working.model_copy(deep=True)

            try:

                message, state_changed = self._apply_action(
                    candidate,
                    action,
                )

                # Check victory or defeat after the action.
                self._update_game_status(candidate)

                # Validate every successful action.
                candidate = self._validate_candidate(candidate)

                working = candidate

                results.append(
                    ActionResult(
                        action=action,
                        success=True,
                        message=message,
                        state_changed=state_changed,
                    )
                )

                # Do not execute more actions after the game ends.
                if working.player.status != "playing":
                    break

            except ActionRejected as error:

                # The candidate is discarded.
                # Earlier successful actions remain in working.
                results.append(
                    ActionResult(
                        action=action,
                        success=False,
                        message=error.message,
                        reason=error.reason,
                        state_changed=False,
                    )
                )

                # Stop the turn at the first failure.
                break

        # One submitted action batch counts as one player turn.
        working.turn_count += 1

        working = self._validate_candidate(working)

        return TurnResult(
            session=working,
            action_results=results,
            completed=True,
        )

    # ==================================================
    # 4. INTERNAL VALIDATION
    # ==================================================

    def _validate_candidate(
        self,
        session: GameSession,
    ) -> GameSession:

        # Rebuild models to trigger Pydantic validation.
        validated = GameSession.model_validate(
            session.model_dump()
        )

        validate_game_state(
            validated,
            self.world,
        )

        # Additional room coverage invariant.
        if set(validated.room_items) != set(self.world.rooms):
            raise ValueError(
                "Game state must contain every configured room."
            )

        return validated

    # ==================================================
    # 5. ACTION DISPATCHER
    # ==================================================

    def _apply_action(
        self,
        session: GameSession,
        action: GameAction,
    ) -> tuple[str, bool]:

        action_type = action.type

        if action_type == "move":
            return self._move(session, action)

        if action_type == "take":
            return self._take(session, action)

        if action_type == "drop":
            return self._drop(session, action)

        if action_type == "use":
            return self._use(session, action)

        if action_type == "talk":
            return self._talk(session, action)

        if action_type == "trade":
            return self._trade(session, action)

        if action_type == "look":
            return self._look(session, action)

        if action_type == "inventory":
            return self._inventory(session)

        raise ActionRejected(
            "invalid_arguments",
            "Unsupported action type.",
        )

    # ==================================================
    # 6. MOVEMENT
    # ==================================================

    def _move(
        self,
        session: GameSession,
        action: GameAction,
    ) -> tuple[str, bool]:

        direction = action.direction
        current_room = session.player.current_room

        room = self.world.rooms[current_room]

        destination = room.exits.get(direction)

        if destination is None:
            raise ActionRejected(
                "no_exit",
                f"There is no exit to the {direction}.",
            )

        # Find whether this exit is a configured locked door.
        matching_door = None

        for door in self.world.doors.values():

            if (
                door.from_room == current_room
                and door.direction == direction
            ):
                matching_door = door
                break

        # Locked-door handling.
        if matching_door is not None:

            door_flag = matching_door.flag

            if not session.flags[door_flag]:

                # Carrying the correct key automatically unlocks it.
                if matching_door.key in session.player.inventory:

                    session.flags[door_flag] = True

                else:
                    raise ActionRejected(
                        "locked_exit",
                        "The door is locked. You need the correct key.",
                    )

        # Move the player.
        session.player.current_room = destination

        message = f"You moved {direction} to {destination}."

        # Check hazards after entering the destination.
        hazard_message = self._trigger_hazards(session)

        if hazard_message:
            message += " " + hazard_message

        return message, True

    # ==================================================
    # 7. HAZARDS
    # ==================================================

    def _trigger_hazards(
        self,
        session: GameSession,
    ) -> str:

        messages = []

        current_room = session.player.current_room

        for hazard in self.world.hazards.values():

            if hazard.room != current_room:
                continue

            if hazard.trigger != "enter":
                continue

            # Each hazard can trigger only once.
            if session.flags[hazard.once_flag]:
                continue

            missing_requirements = [
                flag
                for flag in hazard.requires_flags
                if not session.flags.get(flag, False)
            ]

            if missing_requirements:

                new_health = (
                    session.player.health
                    - hazard.damage_if_missing
                )

                session.player.health = max(
                    self.world.limits.health_min,
                    new_health,
                )

                messages.append(
                    f"The hazard caused "
                    f"{hazard.damage_if_missing} damage."
                )

            else:

                messages.append(
                    "You safely pass the cliffside hazard."
                )

            # Mark the hazard as triggered either way.
            session.flags[hazard.once_flag] = True

        return " ".join(messages)

    # ==================================================
    # 8. TAKE ITEM
    # ==================================================

    def _take(
        self,
        session: GameSession,
        action: GameAction,
    ) -> tuple[str, bool]:

        item_id = action.item_id
        current_room = session.player.current_room

        room_items = session.room_items[current_room]

        if item_id not in room_items:
            raise ActionRejected(
                "item_not_here",
                f"{item_id} is not present in this room.",
            )

        item = self.world.items[item_id]

        if not item.portable:
            raise ActionRejected(
                "not_portable",
                f"{item_id} cannot be carried.",
            )

        if (
            len(session.player.inventory)
            >= self.world.limits.inventory_capacity
        ):
            raise ActionRejected(
                "inventory_full",
                "Your inventory is full.",
            )

        # Transfer the item. Do not copy it.
        room_items.remove(item_id)
        session.player.inventory.append(item_id)

        return (
            f"You picked up {item.name}.",
            True,
        )

    # ==================================================
    # 9. DROP ITEM
    # ==================================================

    def _drop(
        self,
        session: GameSession,
        action: GameAction,
    ) -> tuple[str, bool]:

        item_id = action.item_id

        if item_id not in session.player.inventory:
            raise ActionRejected(
                "item_not_in_inventory",
                f"You are not carrying {item_id}.",
            )

        session.player.inventory.remove(item_id)

        session.room_items[
            session.player.current_room
        ].append(item_id)

        item_name = self.world.items[item_id].name

        return (
            f"You dropped {item_name}.",
            True,
        )

    # ==================================================
    # 10. USE ITEM
    # ==================================================

    def _use(
        self,
        session: GameSession,
        action: GameAction,
    ) -> tuple[str, bool]:

        item_id = action.item_id
        target = action.target

        if item_id not in session.player.inventory:
            raise ActionRejected(
                "item_not_in_inventory",
                f"You are not carrying {item_id}.",
            )

        # Healing items are handled before puzzle interactions.
        item = self.world.items[item_id]

        if item.effect is not None:

            if target not in (None, "self"):
                raise ActionRejected(
                    "wrong_target",
                    "Healing items can only be used on yourself.",
                )

            health_gain = item.effect.get("health")

            if health_gain is not None:

                if session.player.health >= self.world.limits.health_max:
                    raise ActionRejected(
                        "health_full",
                        "Your health is already at maximum.",
                    )

                old_health = session.player.health

                session.player.health = min(
                    self.world.limits.health_max,
                    old_health + health_gain,
                )

                self._consume_item(session, item_id)

                actual_gain = session.player.health - old_health

                return (
                    f"You used {item.name} and restored "
                    f"{actual_gain} health.",
                    True,
                )

        # Door unlocking through use(key, door_target).
        door_result = self._use_door(
            session,
            item_id,
            target,
        )

        if door_result is not None:
            return door_result

        # Ordinary puzzle interactions.
        return self._use_puzzle(
            session,
            item_id,
            target,
        )

    # ==================================================
    # 11. USE KEY ON DOOR
    # ==================================================

    def _use_door(
        self,
        session: GameSession,
        item_id: str,
        target: str | None,
    ) -> tuple[str, bool] | None:

        for door_id, door in self.world.doors.items():

            if target != door.use_target:
                continue

            if session.player.current_room != door.from_room:
                raise ActionRejected(
                    "wrong_room",
                    "You are not standing beside that door.",
                )

            if item_id != door.key:
                raise ActionRejected(
                    "wrong_target",
                    "That item cannot unlock this door.",
                )

            if session.flags[door.flag]:
                raise ActionRejected(
                    "already_completed",
                    "This door is already unlocked.",
                )

            session.flags[door.flag] = True

            return (
                f"You unlocked the {door_id}.",
                True,
            )

        return None

    # ==================================================
    # 12. USE ITEM ON PUZZLE
    # ==================================================

    def _use_puzzle(
        self,
        session: GameSession,
        item_id: str,
        target: str | None,
    ) -> tuple[str, bool]:

        current_room = session.player.current_room

        # ----------------------------------------------
        # MULTI-ITEM PUZZLE: GENERATOR
        # ----------------------------------------------

        for puzzle_id, puzzle in self.world.puzzles.items():

            if not puzzle.requires_items:
                continue

            if item_id not in puzzle.requires_items:
                continue

            if current_room != puzzle.room:
                raise ActionRejected(
                    "wrong_room",
                    f"You cannot use {item_id} here.",
                )

            missing_flags = [
                flag for flag in puzzle.requires_flags
                if not session.flags.get(flag, False)
            ]
            if missing_flags:
                raise ActionRejected(
                    "missing_prerequisite",
                    "You must complete another puzzle step first.",
                )

            if target != "generator":
                raise ActionRejected(
                    "wrong_target",
                    "The component must be used on the generator.",
                )

            if session.flags[puzzle.sets_flag]:
                raise ActionRejected(
                    "already_completed",
                    "The generator has already been repaired.",
                )

            installed_flag = f"{item_id}_installed"

            if session.flags.get(installed_flag, False):
                raise ActionRejected(
                    "already_completed",
                    f"{item_id} has already been installed.",
                )

            # Mark the component as staged.
            session.flags[installed_flag] = True

            # Check whether all required components are staged.
            all_installed = all(
                session.flags.get(
                    f"{required_item}_installed",
                    False,
                )
                for required_item in puzzle.requires_items
            )

            if all_installed:

                # Every required component must still be carried.
                for required_item in puzzle.requires_items:

                    if required_item not in session.player.inventory:
                        raise ActionRejected(
                            "missing_prerequisite",
                            "A required generator component is missing.",
                        )

                # Consume components only when configured to do so.
                if puzzle.consume_items:
                    for required_item in puzzle.requires_items:
                        self._consume_item(session, required_item)

                session.flags[puzzle.sets_flag] = True

                return (
                    "You install the final component. "
                    "The generator is repaired and begins to hum.",
                    True,
                )

            return (
                f"You install {item_id}. "
                "The generator still needs another component.",
                True,
            )

        # ----------------------------------------------
        # SINGLE-ITEM PUZZLES
        # ----------------------------------------------

        matching_item_puzzles = [
            puzzle
            for puzzle in self.world.puzzles.values()
            if puzzle.item == item_id
        ]

        if not matching_item_puzzles:
            raise ActionRejected(
                "wrong_target",
                f"{item_id} has no configured interaction here.",
            )

        # Identify a puzzle using the item and target.
        puzzle = next(
            (
                candidate
                for candidate in matching_item_puzzles
                if candidate.target == target
            ),
            None,
        )

        if puzzle is None:
            raise ActionRejected(
                "wrong_target",
                f"{item_id} cannot be used on {target}.",
            )

        if current_room != puzzle.room:
            raise ActionRejected(
                "wrong_room",
                "You are not in the correct room for this puzzle.",
            )

        if session.flags[puzzle.sets_flag]:
            raise ActionRejected(
                "already_completed",
                "This puzzle step is already completed.",
            )

        missing_flags = [
            flag
            for flag in puzzle.requires_flags
            if not session.flags.get(flag, False)
        ]

        if missing_flags:
            raise ActionRejected(
                "missing_prerequisite",
                "You must complete another puzzle step first.",
            )

        # Apply puzzle result.
        session.flags[puzzle.sets_flag] = True

        if puzzle.consume_item:
            self._consume_item(session, item_id)

        return (
            f"You successfully used {item_id} on {target}.",
            True,
        )

    # ==================================================
    # 13. CONSUME ITEM
    # ==================================================

    def _consume_item(
        self,
        session: GameSession,
        item_id: str,
    ) -> None:

        if item_id not in session.player.inventory:
            raise ActionRejected(
                "item_not_in_inventory",
                f"You are not carrying {item_id}.",
            )

        session.player.inventory.remove(item_id)
        session.consumed_items.append(item_id)

    # ==================================================
    # 14. TALK TO CHARACTER
    # ==================================================

    def _talk(
        self,
        session: GameSession,
        action: GameAction,
    ) -> tuple[str, bool]:

        character_id = action.character_id

        if (
            session.player.current_room != "shop"
            or character_id != self.world.shop.keeper_id
        ):
            raise ActionRejected(
                "character_not_here",
                f"{character_id} is not available here.",
            )

        stock_names = [
            self.world.items[item_id].name
            for item_id in session.shop_stock
        ]

        stock_description = (
            ", ".join(stock_names)
            if stock_names
            else "nothing"
        )

        topic = action.topic

        if topic == "generator":

            message = (
                "Marlo says: The generator needs a metal gear "
                "and copper wire. Both must be installed."
            )

        elif topic == "beacon":

            message = (
                "Marlo says: The beacon needs a working generator, "
                "a spare bulb, oil and matches."
            )

        elif topic == "stock":

            message = (
                f"Marlo says: I currently have {stock_description} "
                "available."
            )

        else:

            message = (
                f"Marlo says: The storm has damaged the lighthouse. "
                f"I currently have {stock_description} in stock. "
                "You have "
                f"{session.player.coins} coins."
            )

        # Talking is informational and does not change game state.
        return message, False

    # ==================================================
    # 15. TRADE WITH MARLO
    # ==================================================

    def _trade(
        self,
        session: GameSession,
        action: GameAction,
    ) -> tuple[str, bool]:

        if session.player.current_room != "shop":
            raise ActionRejected(
                "shopkeeper_not_here",
                "You must be in Marlo's shop to trade.",
            )

        item_id = action.item_id
        operation = action.operation

        if item_id not in self.world.items:
            raise ActionRejected(
                "invalid_arguments",
                f"Unknown item ID: {item_id}.",
            )

        item = self.world.items[item_id]

        # ----------------------------------------------
        # BUY
        # ----------------------------------------------

        if operation == "buy":

            if item_id not in session.shop_stock:
                raise ActionRejected(
                    "item_not_in_stock",
                    f"{item.name} is not available in the shop.",
                )

            if item.buy_price is None:
                raise ActionRejected(
                    "not_accepted",
                    f"{item.name} is not available for purchase.",
                )

            if (
                len(session.player.inventory)
                >= self.world.limits.inventory_capacity
            ):
                raise ActionRejected(
                    "inventory_full",
                    "Your inventory is full.",
                )

            if session.player.coins < item.buy_price:
                raise ActionRejected(
                    "insufficient_funds",
                    f"You need {item.buy_price} coins to buy {item.name}.",
                )

            # Complete the transaction.
            session.player.coins -= item.buy_price
            session.shop_stock.remove(item_id)
            session.player.inventory.append(item_id)

            return (
                f"You bought {item.name} for {item.buy_price} coins.",
                True,
            )

        # ----------------------------------------------
        # SELL
        # ----------------------------------------------

        if operation == "sell":

            if item_id not in session.player.inventory:
                raise ActionRejected(
                    "item_not_in_inventory",
                    f"You are not carrying {item.name}.",
                )

            if not self.world.shop.buyback or item.sell_value <= 0:
                raise ActionRejected(
                    "not_accepted",
                    f"Marlo will not buy {item.name}.",
                )

            # Complete the transaction.
            session.player.inventory.remove(item_id)
            session.shop_stock.append(item_id)
            session.player.coins += item.sell_value

            return (
                f"You sold {item.name} for {item.sell_value} coins.",
                True,
            )

        raise ActionRejected(
            "invalid_arguments",
            "Trade operation must be buy or sell.",
        )

    # ==================================================
    # 16. LOOK AROUND
    # ==================================================

    def _look(
        self,
        session: GameSession,
        action: GameAction,
    ) -> tuple[str, bool]:

        current_room = session.player.current_room
        room = self.world.rooms[current_room]

        target = action.target

        # No target: describe the current room.
        if target is None:

            visible_items = session.room_items[current_room]

            item_names = [
                self.world.items[item_id].name
                for item_id in visible_items
            ]

            exits = list(room.exits.keys())

            return (
                f"{room.name}. {room.description} "
                f"Visible items: {item_names}. "
                f"Available exits: {exits}.",
                False,
            )

        # Inspect a visible room feature.
        if target in room.features:

            return (
                f"You examine {target}. "
                f"It is part of {room.name}.",
                False,
            )

        # Inspect an item present in the room.
        if target in session.room_items[current_room]:

            item = self.world.items[target]

            return (
                f"You examine {item.name}. "
                f"It is {'portable' if item.portable else 'not portable'}.",
                False,
            )

        # Inspect the visible shopkeeper.
        if (
            target == self.world.shop.keeper_id
            and current_room == "shop"
        ):

            return (
                "Marlo is the shopkeeper. "
                "He sells emergency supplies and buys selected items.",
                False,
            )

        # Also support matching a visible item's display name.
        for item_id in session.room_items[current_room]:

            item = self.world.items[item_id]

            if target == item.name.lower():

                return (
                    f"You examine {item.name}.",
                    False,
                )

        raise ActionRejected(
            "target_not_visible",
            f"{target} is not visible in this room.",
        )

    # ==================================================
    # 17. VIEW INVENTORY
    # ==================================================

    def _inventory(
        self,
        session: GameSession,
    ) -> tuple[str, bool]:

        inventory = session.player.inventory

        item_names = [
            self.world.items[item_id].name
            for item_id in inventory
        ]

        return (
            f"Inventory: {item_names}. "
            f"Capacity: {len(inventory)}/"
            f"{self.world.limits.inventory_capacity}. "
            f"Coins: {session.player.coins}.",
            False,
        )

    # ==================================================
    # 18. VICTORY AND DEFEAT
    # ==================================================

    def _update_game_status(
        self,
        session: GameSession,
    ) -> None:

        # Defeat takes priority if health reaches zero.
        if (
            session.player.health
            <= self.world.loss.health_at_or_below
        ):

            session.player.status = "lost"
            return

        # Victory requires the correct room and all win flags.
        if session.player.current_room != self.world.win.room:
            return

        all_requirements_met = all(
            session.flags.get(flag, False)
            for flag in self.world.win.requires_flags
        )

        if all_requirements_met:
            session.player.status = "won"