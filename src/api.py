"""FastAPI application factory and assessment-facing endpoints."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from src.ai_parser import ParserServiceError
from src.game_engine import GameEngine
from src.narrator import GameNarrator
from src.state_manager import SessionNotFoundError
from src.turn_service import TurnService


class TurnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: str = Field(min_length=1, max_length=128)
    player_text: str = Field(min_length=1, max_length=2000)


def create_app(world, session_manager, parser, narrator=None, serve_frontend=True):
    app = FastAPI(
        title="The Last Light API",
        version="1.0.0",
        description="AI-powered deterministic text adventure.",
    )
    engine = GameEngine(world)
    narrator = narrator or GameNarrator()
    turn_service = TurnService(world, engine, parser, narrator)

    app.state.world = world
    app.state.session_manager = session_manager
    app.state.engine = engine
    app.state.parser = parser
    app.state.turn_service = turn_service

    @app.exception_handler(RequestValidationError)
    async def invalid_request_handler(request, exc):
        return JSONResponse(
            status_code=400,
            content={"error": "invalid_request", "details": exc.errors()},
        )

    @app.get("/api/health")
    def health():
        return {
            "status": "ok",
            "game": world.game.title,
            "version": world.game.version,
        }

    @app.post("/api/new")
    def new_game():
        session = session_manager.create_session()
        return {
            "session_id": session.session_id,
            "session": session.model_dump(mode="json"),
            "message": (
                "You arrive at Storm Harbor. The lighthouse beacon has gone dark."
            ),
        }

    @app.post("/api/turn")
    def submit_turn(request: TurnRequest):
        try:
            session = session_manager.get_session(request.session_id)
        except SessionNotFoundError:
            raise HTTPException(status_code=404, detail="Unknown game session.")

        try:
            result = turn_service.process_turn(session, request.player_text)
        except ParserServiceError as exc:
            # The parser runs before the engine; no save occurs on failure.
            raise HTTPException(status_code=503, detail=str(exc))

        updated_session = result["session"]
        if not result["needs_clarification"] and session.player.status == "playing":
            session_manager.save_session(updated_session)

        return {
            "session_id": request.session_id,
            "session": updated_session.model_dump(mode="json"),
            "message": result["message"],
            "needs_clarification": result["needs_clarification"],
            "action_results": result["action_results"],
        }

    if serve_frontend:
        frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
        if frontend_dir.is_dir():
            app.mount(
                "/", StaticFiles(directory=frontend_dir, html=True), name="frontend"
            )

    return app
