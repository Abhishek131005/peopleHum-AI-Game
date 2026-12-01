"""Grounded narration for deterministic and Ollama-backed modes."""

import json
import logging
import os

import requests

from src.ai_parser import ParserServiceError


logger = logging.getLogger(__name__)


class GameNarrator:
    """Deterministic narrator used in mock mode and tests."""

    def narrate(self, turn_result):
        messages = [
            result.message if result.success
            else f"Action rejected: {result.message}"
            for result in turn_result.action_results
        ]
        status = turn_result.session.player.status
        if status == "won":
            messages.append(
                "The lighthouse beacon shines across the stormy sea. "
                "You have restored the light and saved the island."
            )
        elif status == "lost":
            messages.append(
                "Your health has reached zero. The adventure is over."
            )
        return " ".join(messages) or "No action was executed."


class OllamaNarrator:
    """Generate prose using only the deterministic engine's results."""

    SYSTEM_PROMPT = """You are the narrator for The Last Light text adventure.
Write 1-3 concise, atmospheric sentences directly to the player in second
person. Return only the in-world narration: no analysis, explanations,
headings, or references to instructions, JSON, action results, or final state.
Use only the supplied facts. Do not invent items, events, locations, health
changes, puzzle progress, or dialogue. If an action failed, clearly say so and
do not imply it succeeded. The final game status is authoritative. Never claim
victory unless status is 'won', and never claim defeat unless status is 'lost'.
You do not control or modify game state."""

    META_COMMENTARY_MARKERS = (
        "we are given",
        "we are asked",
        "we must",
        "we need to",
        "we cannot invent",
        "the final state",
        "final_state",
        "action_results",
        "important:",
        "key points:",
        "steps:",
        "using only",
        "do not invent",
        "the response should",
        "based on the supplied",
        "as an ai",
        "i should",
        "i will",
        "let me",
    )

    def __init__(self, model=None, base_url=None, timeout=30, http_post=None):
        self.model = model or os.getenv("OLLAMA_MODEL", "qwen3:4b")
        self.base_url = (base_url or os.getenv(
            "OLLAMA_BASE_URL", "http://localhost:11434"
        )).rstrip("/")
        self.timeout = timeout
        self.http_post = http_post or requests.post

    def narrate(self, turn_result):
        player = turn_result.session.player
        facts = {
            "action_results": [
                {"success": r.success, "message": r.message, "reason": r.reason}
                for r in turn_result.action_results
            ],
            "final_state": {
                "room": player.current_room,
                "health": player.health,
                "coins": player.coins,
                "inventory": player.inventory,
                "status": player.status,
                "flags": turn_result.session.flags,
            },
        }
        try:
            response = self.http_post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "stream": False,
                    "think": False,
                    "messages": [
                        {"role": "system", "content": self.SYSTEM_PROMPT},
                        {"role": "user", "content": json.dumps(facts)},
                    ],
                    "options": {"temperature": 0.2, "num_predict": 140},
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            message = response.json()["message"]["content"]
            if not isinstance(message, str) or not message.strip():
                raise ValueError("Empty narration")
            message = message.strip()
            lowered_message = message.lower()
            if any(
                marker in lowered_message
                for marker in self.META_COMMENTARY_MARKERS
            ):
                logger.warning(
                    "Ollama narration contained meta-commentary; "
                    "using deterministic narration."
                )
                return GameNarrator().narrate(turn_result)
            return message
        except (requests.RequestException, KeyError, TypeError, ValueError) as exc:
            raise ParserServiceError(
                "The narration model is unavailable or returned invalid output. "
                "The turn was not saved."
            ) from exc
