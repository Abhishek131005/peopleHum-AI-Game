# DECISIONS.md — Engineering decisions

1. **Original world: The Last Light.** No candidate-specific starter kit was provided. We therefore author a compact, original world and clearly label all detailed mechanics as project decisions.
2. **Python + FastAPI.** Python keeps the deterministic engine readable and FastAPI provides typed request/response validation with low setup overhead.
3. **Ollama with `qwen3:4b`.** Runtime inference is local, matching the brief's local-model constraint. The model is replaceable behind one LLM client interface.
4. **Pydantic action schemas.** Model output is untrusted. Typed schemas validate shape; the rule engine separately validates game legality.
5. **Deterministic engine owns state.** The LLM only proposes actions and narrates outcomes. It cannot write health, coins, inventory, flags, room or status.
6. **SQLite for sessions.** It persists session state without an external database service. Each turn is committed transactionally after successful parsing and deterministic execution.
7. **YAML world configuration.** Rooms, exits, items, doors, shop stock and puzzle definitions are data, not hard-coded into the parser prompt.
8. **Vanilla HTML/CSS/JS frontend.** The assessment needs a small playable interface and debug panel, not a complex frontend framework.
9. **Mock mode keeps the real engine.** Mock mode replaces only parser/narrator model calls. It does not bypass action validation or state invariants.
10. **Compact context.** Each parser call receives the current room, visible objects, exits, inventory, relevant flags and supported action schema rather than the full conversation transcript. This controls prompt growth and latency.
11. **Item conservation uses a consumed ledger.** Consumed puzzle components remain accounted for rather than silently disappearing.
12. **Sequential multi-action semantics.** Actions execute in order and stop at the first failure; earlier successes persist, matching the brief's described behaviour.
