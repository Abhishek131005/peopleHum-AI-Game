# Product Brief — The Last Light

## Product

The Last Light is a browser-based natural-language text adventure. A player explores a storm-damaged island, gathers supplies, repairs a generator, and restores a lighthouse beacon.

## Audience and problem

The game is designed for assessment reviewers and first-time players. Players should be able to describe an action naturally and understand where they can travel, what they can pick up, and what they have already accomplished.

## Player experience

- Enter commands such as “Take the rope” or “Go north”.
- Use the live island map to see rooms, compass exits, locked paths, ground items, and the current location.
- Track carried items, health, coins, puzzle progress, and the final win/loss state.
- Receive grounded responses based on actions the game engine actually accepted.

## Product principles

- Ollama with `qwen3:4b` interprets natural-language commands in model mode.
- The deterministic Python engine is the sole authority for game rules and state changes.
- Pydantic validates structured parser output before it reaches the engine.
- Mock mode provides a fast, reproducible demo and test path; it does not measure natural-language understanding.
- The evaluation runner measures deterministic engine conformance, not LLM accuracy.

## Scope and success

The application includes a FastAPI backend, browser UI, SQLite sessions, eight action types, a deterministic evaluation runner, and an end-to-end winning walkthrough. Current verification: 143 automated tests pass; the five authored evaluation scenarios pass all 13 turns.

## Assessment requirement mapping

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
| Browser UI and live island map | `frontend/`, with map metadata from `src/api.py` |
| Automated tests | `tests/` |
| Deterministic evaluation scenarios | `last_light_spec/eval/sample_sessions.jsonl` and `eval/run_eval.py` |
| Demo video | [Watch on Google Drive](https://drive.google.com/file/d/1qqdddw6s06wUrVCFag9Kg0Cvh99Utnmh/view?usp=drive_link) |

## Scope and provenance

The game world, item catalogue, prices, health values, hazards and puzzle mechanics are original project design decisions recorded in `last_light_spec/RULES.md` and `world.yaml`. The evaluation scenarios are project-authored fixtures, not supplied benchmark results. The evaluation runner measures deterministic engine conformance, not LLM interpretation accuracy.
