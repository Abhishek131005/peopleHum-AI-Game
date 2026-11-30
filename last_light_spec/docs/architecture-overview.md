# Architecture overview

Player text -> LLM parser -> Pydantic schema validation -> deterministic rule engine -> state invariant checks -> transactional persistence -> LLM narrator -> UI.

The parser proposes only one or more of the eight supported action types. It never changes game state. The deterministic engine validates canonical IDs, current location, inventory, prices, puzzle prerequisites and end conditions. The narrator receives execution results and the final state and may only describe those facts.

Mock mode replaces parser/narrator model calls with deterministic fixtures. It must not bypass the real rule engine.
