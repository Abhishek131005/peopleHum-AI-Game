"""Coordinates parsing, deterministic execution and narration."""

from src.actions import GameAction
from src.ai_parser import ParserServiceError
from src.parser_context import build_parser_context


class TurnService:
    def __init__(self, world, engine, parser, narrator):
        self.world = world
        self.engine = engine
        self.parser = parser
        self.narrator = narrator

    def process_turn(self, session, player_text):
        # Terminal sessions are immutable. Ask the engine to return its
        # canonical game_over rejection without incrementing turn_count.
        if session.player.status != "playing":
            result = self.engine.execute_turn(
                session, [GameAction(type="look")]
            )
            return {
                "session": result.session,
                "message": "The game has already ended.",
                "needs_clarification": False,
                "action_results": [
                    {"success": r.success, "message": r.message,
                     "reason": r.reason, "state_changed": r.state_changed}
                    for r in result.action_results
                ],
            }

        context = build_parser_context(self.world, session)
        # No engine call occurs until the complete parser response is valid.
        parsed = self.parser.parse(player_text, context)

        if parsed.needs_clarification:
            return {
                "session": session,
                "message": parsed.clarification_question,
                "needs_clarification": True,
                "action_results": [],
            }

        if not parsed.actions:
            raise ParserServiceError(
                "Parser returned neither actions nor clarification."
            )

        result = self.engine.execute_turn(session, parsed.actions)
        return {
            "session": result.session,
            "message": self.narrator.narrate(result),
            "needs_clarification": False,
            "action_results": [
                {"success": r.success, "message": r.message,
                 "reason": r.reason, "state_changed": r.state_changed}
                for r in result.action_results
            ],
        }
