# Assessment Requirement Mapping

| Assessment / project requirement | Implementation |
|---|---|
| Natural-language player input | `src/ai_parser.py` using Ollama |
| Structured parser output | `src/parser_models.py` and `src/actions.py` |
| Exactly eight action types | `move`, `take`, `drop`, `use`, `talk`, `trade`, `look`, `inventory` |
| Deterministic game rules | `src/game_engine.py` |
| Ordered multi-action turns | `GameEngine.execute_turn()` |
| Stop at first rejected action | Engine turn loop |
| Preserve earlier successful actions | Per-action candidate state |
| Clarification without mutation | `ParsedTurn` and `TurnService` |
| Model failure without partial persistence | Parse/narrate before `save_session`; API returns `503` |
| Grounded narration | `src/narrator.py` |
| Item conservation and state invariants | `src/game_models.py` and engine validation |
| Health, hazards, economy and puzzles | `src/game_engine.py` driven by `world.yaml` |
| API health endpoint | `GET /api/health` |
| New game endpoint | `POST /api/new` |
| Turn endpoint | `POST /api/turn` |
| Persistent sessions | `src/database.py` using SQLite |
| Browser UI | `frontend/` |
| Automated tests | `tests/` |
| Deterministic evaluation scenarios | `last_light_spec/eval/sample_sessions.jsonl` and `eval/run_eval.py` |

## Scope and provenance

The game world, item catalogue, prices, health values, hazards and puzzle mechanics are original project design decisions recorded in `last_light_spec/RULES.md` and `world.yaml`. The evaluation scenarios are project-authored fixtures, not supplied benchmark results. The evaluation runner measures deterministic engine conformance, not LLM interpretation accuracy.
