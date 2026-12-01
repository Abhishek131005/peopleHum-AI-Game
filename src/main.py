"""Application entry point."""

import os
from pathlib import Path

from dotenv import load_dotenv

from src.ai_parser import AIActionParser, MockActionParser
from src.api import create_app
from src.database import SQLiteSessionManager
from src.mock_fixtures import MOCK_FIXTURES
from src.narrator import GameNarrator, OllamaNarrator
from src.world_loader import load_world

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORLD_PATH = PROJECT_ROOT / "last_light_spec" / "world.yaml"
DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", str(PROJECT_ROOT / "data" / "last_light.db"))
)

world = load_world(WORLD_PATH)
session_manager = SQLiteSessionManager(DATABASE_PATH, world)

if os.getenv("MOCK_LLM", "0").strip() == "1":
    parser = MockActionParser(MOCK_FIXTURES)
    narrator = GameNarrator()
else:
    parser = AIActionParser()
    narrator = OllamaNarrator()

app = create_app(world, session_manager, parser, narrator=narrator)
