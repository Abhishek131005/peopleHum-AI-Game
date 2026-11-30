
from src.world_loader import load_world
from src.game_models import create_game_session
from src.game_engine import GameEngine
from src.actions import GameAction


# Load world
world = load_world("last_light_spec/world.yaml")

# Create session
session = create_game_session(
    world,
    "manual-test-session",
)

# Create engine
engine = GameEngine(world)

print("\nINITIAL STATE")
print(session.model_dump())

# Look around
result = engine.execute_action(
    session,
    GameAction(type="look"),
)

session = result.session

print("\nLOOK RESULT")
print(result.action_results[0].message)

# Take rope
result = engine.execute_action(
    session,
    GameAction(
        type="take",
        item_id="rope",
    ),
)

session = result.session

print("\nTAKE RESULT")
print(result.action_results[0].message)

# Check inventory
result = engine.execute_action(
    session,
    GameAction(type="inventory"),
)

session = result.session

print("\nINVENTORY RESULT")
print(result.action_results[0].message)

# Print final state
print("\nFINAL STATE")
print("Room:", session.player.current_room)
print("Inventory:", session.player.inventory)
print("Coins:", session.player.coins)
print("Health:", session.player.health)
print("Turn count:", session.turn_count)