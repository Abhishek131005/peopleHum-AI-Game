# AI-Assisted Development and Verification Log

AI assistance was used during implementation planning, code review, test design and documentation drafting. The project owner remains responsible for understanding and verifying the submitted implementation.

## Components reviewed

- Pydantic action and parser-response schemas.
- Deterministic game engine and item/state invariants.
- Ollama parser request/response handling.
- Parser context construction and grounded narration.
- FastAPI endpoints and SQLite persistence.
- Browser interface, live map rendering and deterministic evaluation runner.
- Parser normalization for observed Qwen field-placement errors and guarded narrator output.

## Verification approach

Generated or revised code was checked against the project-authored `RULES.md` and `world.yaml`. Automated tests exercise action validation, game-state invariants, parser handling, API behaviour, persistence, terminal immutability and a complete winning walkthrough. The evaluation runner compares five authored scenarios against expected engine actions and state.

Latest local verification: `python -m pytest -q` completed with 143 passing tests. `python eval/run_eval.py` passed all five scenarios and all 13 turns. The model-backed app was also exercised through a complete winning walkthrough; browser checks confirmed the map highlights movement and removes picked-up items from room displays.

## Model boundaries

Player text is untrusted. The parser can propose only the eight declared action types. Pydantic validates the output, and the deterministic Python engine remains the only component allowed to change game state. The narrator receives execution results and final state, and is instructed not to invent events or claim failed actions succeeded.

## Limitations

- Mock parser mode recognises exact fixture phrases only.
- The deterministic evaluation runner does not measure LLM natural-language accuracy.
- LLM output quality and latency depend on the local Ollama installation and selected model.
- The application is a local assessment project, not a hardened public deployment.
- The project owner uploaded the demo video to [Google Drive](https://drive.google.com/file/d/1qqdddw6s06wUrVCFag9Kg0Cvh99Utnmh/view?usp=drive_link).
