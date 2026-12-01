# Architecture and Engineering Decisions

## 1. LLM as interpreter, Python as authority

Ollama translates untrusted player text into a structured `ParsedTurn`. Pydantic rejects malformed output. The deterministic engine alone decides whether actions are legal and performs state changes. The model never writes game state.

## 2. Exactly eight actions

The parser and engine support `move`, `take`, `drop`, `use`, `talk`, `trade`, `look` and `inventory`. Door unlocking is performed through `use(key, door)` or automatic key-aware movement, avoiding a ninth action type.

## 3. Ordered multi-action turns

Actions execute in parser order. A failed action stops the batch; successful earlier actions remain applied. Each action uses a candidate copy so a rejected action cannot partially mutate state.

## 4. State invariants

The engine validates health, coins, inventory capacity, references, flags and global item conservation after successful state-changing actions. Every canonical item exists in exactly one room, inventory, shop stock or consumed ledger.

## 5. Clarification and failure safety

Ambiguous input returns a clarification response without executing actions. Parser and narrator model calls happen before API persistence. A model failure returns `503` and leaves the stored session unchanged.

## 6. Persistence

SQLite stores Pydantic-validated session JSON. Each update is committed transactionally. The manager validates state before writing and validates it again after reading.

## 7. Narration

The Ollama narrator receives only engine results and final state. Its prompt prohibits invented events and false success claims. Mock mode uses a deterministic narrator.

If Ollama returns recognizable meta-commentary instead of player-facing narration, the app logs a warning and uses the deterministic engine result as a safe fallback.

## 8. Mock mode

Mock mode substitutes deterministic parser fixtures and narration, while continuing to use the exact same Pydantic validation, deterministic engine and persistence layers. It is a repeatable demonstration mode, not an LLM benchmark.

## 9. Live island map

The API returns room names, exits, lock state, and item display names alongside each session. The browser combines this static world metadata with the authoritative session's current room-item locations and inventory, so the map cannot mutate game state and stays synchronized after turns. A small fixed 2D layout gives each room a stable position; compass exit labels are derived from the world configuration.

## 10. Demo mode and evaluation

The short screen-recorded walkthrough uses mock mode so commands respond quickly and repeatably. The recording explicitly identifies this; it does not present mock fixtures as LLM parsing. The deterministic evaluation runner is shown separately as evidence of engine-rule conformance, not model accuracy.
