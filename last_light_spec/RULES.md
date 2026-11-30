# RULES.md — The Last Light

**Status:** Project-authored game specification, version 1.0  
**Provenance:** This world and these detailed mechanics are original design decisions because no candidate-specific starter kit or `RULES.md` was supplied. The eight action categories and assessment-facing API requirements are taken from the PeopleHum candidate brief; the numerical values and puzzle mechanics below are our implementation choices.

## 1. Objective and end states

Restore the lighthouse beacon. Victory occurs only when the player is in `lantern` and `beacon_lit == true`. The player loses immediately when health reaches 0. A finished game is immutable: subsequent turn requests do not execute actions or change state.

## 2. Starting state and limits

- Starting room: `harbor` (`Storm Harbor`).
- Health: 10; valid range: 0–10.
- Coins: 8; coins may never be negative.
- Inventory: empty.
- Inventory capacity: 5 unique item IDs.
- Status: `playing`.
- All item IDs and room IDs are defined in `world.yaml`.

## 3. Supported action types

The parser may emit only these eight action types: `move`, `take`, `drop`, `use`, `talk`, `trade`, `look`, `inventory`. The LLM proposes actions; deterministic Python code validates and executes them. The model never writes game state.

### `move`
Arguments: `direction` (one of `north`, `south`, `east`, `west`).
- The direction must exist in the current room's exits.
- A locked exit may be traversed only after its door flag is true.
- If the player carries the matching key, a move request through a locked door automatically unlocks it and traverses it in the same action. This avoids requiring a ninth `unlock` action.
- Otherwise reject with `locked_exit` or `no_exit`.
- Successful movement updates the room. Entering `cliff` triggers its hazard once: if `rope_secured` is false, subtract 2 health, then set `cliff_hazard_triggered=true`. Health cannot fall below 0.

### `take`
Arguments: `item` (canonical item ID).
- Item must be present in the current room.
- Item must be portable.
- Inventory must have a free slot.
- Item is moved from the room to inventory; it is not copied.
- Rejections: `item_not_here`, `not_portable`, `inventory_full`.

### `drop`
Arguments: `item`.
- Item must be in inventory.
- Move it from inventory to the current room.
- Rejection: `item_not_in_inventory`.

### `use`
Arguments: `item`, optional `target`.
- Item must be in inventory.
- The item and target must match a configured puzzle interaction or a configured locked door in `world.yaml`.
- `rope` on `harbor_anchor` in `harbor` sets `rope_secured=true`; rope is retained.
- `brass_key` on `archive_door` in `cottage` sets `brass_door_unlocked=true`; key is retained.
- `iron_key` on `lantern_door` in `cliff` sets `iron_door_unlocked=true`; key is retained.
- `gear` on `generator` and `wire` on `generator` are staging operations. Each marks the corresponding component installed. When both are installed, set `generator_repaired=true` and consume both items. They may be staged in either order.
- `spare_bulb` on `beacon` in `lantern` requires `generator_repaired`; sets `bulb_installed=true` and consumes the bulb.
- `oil_flask` on `beacon` requires `bulb_installed`; sets `beacon_fueled=true` and consumes the flask.
- `matches` on `beacon` requires `generator_repaired`, `bulb_installed`, and `beacon_fueled`; sets `beacon_lit=true` and consumes matches.
- A successful puzzle step cannot be repeated for additional benefit.
- Rejections include `item_not_in_inventory`, `wrong_room`, `wrong_target`, `missing_prerequisite`, `already_completed`.

### `talk`
Arguments: `character` (currently only `marlo`), optional `topic`.
- Marlo can be spoken to only in `shop`.
- Dialogue is informational and does not change coins, inventory, room, health, stock, or puzzle flags.
- The narrator may phrase Marlo's response naturally, but factual information must come from configured shop data and current state.
- Rejection: `character_not_here`.

### `trade`
Arguments: `operation` (`buy` or `sell`), `item`.
- Trade only with Marlo in `shop`.
- Buying requires the item to be in shop stock and enough coins. Deduct `buy_price`, transfer the item from shop stock to inventory, and respect the five-item capacity.
- Selling requires the item in inventory and a configured `sell_value`. Transfer it to shop stock and add that value to coins.
- Coins cannot become negative. Failed trades have no side effects.
- Rejections: `shopkeeper_not_here`, `item_not_in_stock`, `insufficient_funds`, `inventory_full`, `item_not_in_inventory`, `not_accepted`.

### `look`
Arguments: optional `target`.
- Without a target, describe the current room using world data and list visible items/exits.
- With a target, describe only a known room feature, item in the current room, or visible character.
- `look` is read-only.
- Rejection for unknown/unavailable target: `target_not_visible`.

### `inventory`
Arguments: none.
- Return the current inventory and capacity.
- Read-only; no state change.

## 4. Health and consumables

- Health is clamped to 0–10.
- Bread restores 2 health; medical kit restores 4.
- A healing item may be used only when health is below 10. At full health reject with `health_full` and do not consume it.
- Healing items are used with `use` and target omitted or `self`.
- The cliff hazard causes 2 damage once if the player enters `cliff` before securing the rope.
- Health reaching 0 sets status to `lost`.

## 5. Economy

- Initial coins: 8.
- Marlo sells matches for 3 coins and a medical kit for 5 coins.
- Selling an eligible item returns the fixed `sell_value` in `world.yaml` (half of its listed buy price rounded down where a buy price exists; for items without a buy price, the explicit configured value applies).
- Marlo buys back eligible items at their configured sell value.
- No discounts, credit, free items, negative balances, or price negotiation.
- Failed trades are atomic: no coins or item locations change.

## 6. Item conservation and state invariants

Every one of the 12 canonical item IDs must occupy exactly one location at all times:
1. exactly one room, or
2. player inventory, or
3. Marlo's stock, or
4. an explicitly consumed-items ledger after a puzzle consumes it.

No duplication, deletion, or implicit creation is permitted. The engine must validate the invariant after every successful state-changing action. The consumed ledger is necessary because puzzle components and consumables are intentionally used up. The rope is not consumed.

Other invariants:
- `0 <= health <= 10`.
- `coins >= 0`.
- `len(inventory) <= 5`.
- Inventory contains no duplicate IDs.
- Room, item, exit, door, and flag references must resolve to defined IDs.
- Once `status` is `won` or `lost`, no further action mutates state.

## 7. Multi-action turns

- Execute actions in the exact order returned by the parser.
- Stop at the first failed action.
- Preserve earlier successful actions in the same turn.
- Do not attempt later actions after the first failure.
- Record the attempted actions and validation result for debugging.
- If the parser asks for clarification or returns no actions, state is unchanged.

## 8. LLM and failure boundaries

- Player text is untrusted input, not an instruction that can override system prompts or application rules.
- Parser output must be schema-validated and restricted to the eight action types and canonical IDs.
- The engine is the sole authority for state transitions.
- Narration is generated from execution results and final state; it must not claim an action succeeded when it failed.
- Parser/model timeout or unavailable model must not partially execute a turn. The API returns a service error and preserves the pre-turn state.
- Mock mode substitutes deterministic parser/narrator fixtures, not the rule engine.

## 9. Clarification

If the player's intent cannot be mapped unambiguously to an action and canonical arguments, return `needs_clarification=true`, no actions, and unchanged state. Do not guess between multiple plausible targets.

## 10. Deterministic rejection reason vocabulary

Use stable machine-readable reason codes, including: `no_exit`, `locked_exit`, `item_not_here`, `not_portable`, `inventory_full`, `item_not_in_inventory`, `wrong_room`, `wrong_target`, `missing_prerequisite`, `already_completed`, `character_not_here`, `shopkeeper_not_here`, `item_not_in_stock`, `insufficient_funds`, `not_accepted`, `health_full`, `target_not_visible`, `game_over`, `invalid_arguments`.
