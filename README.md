# The Last Light

**The Last Light** is a natural-language text adventure built for the PeopleHum AI Game Master assessment. The player explores a storm-damaged island and restores a lighthouse beacon.

The language model interprets player text and produces structured actions. A deterministic Python engine is the sole authority for game rules and state transitions.

## Architecture

```text
Browser UI
   | HTTP
FastAPI endpoints
   |
TurnService
   |----------------------|
Ollama action parser   Game engine
   |                     |
Pydantic validation   State invariants
   |                     |
   |                 SQLite persistence
   |                     |
Grounded Ollama narrator (or deterministic mock narrator)
   |
Browser adventure log
```

The parser cannot directly modify state. The engine validates movement, inventory, trading, puzzles, hazards, item conservation, victory and defeat. Narration receives the engine's execution results and final state.

The browser includes a live 2D island map with directional exits, locked paths, ground items and a marker for the player's current room. It refreshes from the returned game state after each turn, so movement and item pickups are reflected immediately.

## Assessment deliverables

- Product brief: [BRIEF.md](BRIEF.md)
- Decisions log: [DECISIONS.md](DECISIONS.md)
- AI usage log: [AI_LOG.md](AI_LOG.md)
- Backend, browser UI and deterministic evals: `src/`, `frontend/`, `eval/`, and `last_light_spec/eval/`
- Demo video: [Watch on Google Drive](https://drive.google.com/file/d/1qqdddw6s06wUrVCFag9Kg0Cvh99Utnmh/view?usp=drive_link)

## Technology

- Python 3.11+
- FastAPI and Uvicorn
- Pydantic v2
- Ollama with `qwen3:4b`
- SQLite
- HTML, CSS and JavaScript
- Pytest and pytest-cov

## Windows setup

1. Open PowerShell in the project directory.
2. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env`.
5. For a deterministic demonstration, leave `MOCK_LLM=1`.
6. Start the server:

   ```powershell
   python -m uvicorn src.main:app --reload
   ```

7. Open `http://127.0.0.1:8000/` to play or `http://127.0.0.1:8000/docs` to inspect the API.

## Ollama mode

Install and start Ollama, then download the configured model:

```powershell
ollama pull qwen3:4b
```

Set `MOCK_LLM=0` in `.env`, then restart Uvicorn. The application uses Ollama's local `/api/chat` endpoint for both structured action parsing and grounded narration. If either model call fails, the API returns `503`; the candidate session is not persisted.

## Mock mode

`MOCK_LLM=1` selects deterministic parser fixtures and a deterministic narrator. It requires no running model and is suitable for repeatable API and UI demonstrations. Mock mode recognises only the exact phrases listed in `src/mock_fixtures.py`; it is not intended to measure natural-language understanding.
The exact player commands in `last_light_spec/walkthrough.txt` are supported in mock mode, and an API integration test verifies that they complete the game.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/new` | Create and persist a new session |
| POST | `/api/turn` | Parse and execute one player instruction |

Example turn body:

```json
{
  "session_id": "ID returned by /api/new",
  "player_text": "Look around"
}
```

Expected error statuses: `400` invalid request, `404` unknown session, `503` model unavailable/invalid model output. Rule rejections and clarification are normal game responses with HTTP `200`.

## Tests and evaluation

Run all automated tests:

```powershell
python -m pytest -v
```

Run coverage:

```powershell
python -m pytest --cov=src --cov-report=term-missing
```

Run the five project-authored deterministic engine evaluation scenarios:

```powershell
python eval/run_eval.py
```

The evaluation runner reads `last_light_spec/eval/sample_sessions.jsonl` and writes `eval/results.json`. It evaluates deterministic engine behaviour against expected actions and states. It does **not** measure LLM parsing accuracy.

## Project specification

- `last_light_spec/RULES.md`: executable game rules and invariants.
- `last_light_spec/world.yaml`: world, rooms, items, doors, puzzles and economy.
- `last_light_spec/walkthrough.txt`: intended complete winning route.
- `last_light_spec/DECISIONS.md`: original world and design decisions.
- `BRIEF.md`: assessment requirement mapping.
- `DECISIONS.md`: implementation architecture decisions.
- `AI_LOG.md`: AI-assisted development and verification notes.
