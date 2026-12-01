
"""Build the game context supplied to the AI parser."""

def build_parser_context(world, session):
    """Create a compact, read-only snapshot for the AI."""

    room_id = session.player.current_room
    room = world.rooms[room_id]

    visible_items = []

    for item_id in session.room_items.get(room_id, []):
        item = world.items[item_id]

        visible_items.append({
            "id": item_id,
            "name": item.name,
            "portable": item.portable,
        })

    inventory = []

    for item_id in session.player.inventory:
        item = world.items[item_id]

        inventory.append({
            "id": item_id,
            "name": item.name,
        })

    exits = {}

    for direction, destination in room.exits.items():
        exits[direction] = {
            "destination": destination,
            "locked": False,
        }

        for door in world.doors.values():
            if (
                door.from_room == room_id
                and door.direction == direction
            ):
                exits[direction]["locked"] = not session.flags[
                    door.flag
                ]

    visible_characters = []

    if (
        world.shop.keeper_id in room.features
        and room_id == "shop"
    ):
        visible_characters.append({
            "id": world.shop.keeper_id,
            "name": "Marlo",
        })

    return {
        "current_room": {
            "id": room_id,
            "name": room.name,
            "description": room.description,
        },
        "health": session.player.health,
        "coins": session.player.coins,
        "inventory": inventory,
        "inventory_capacity": world.limits.inventory_capacity,
        "visible_items": visible_items,
        "visible_features": list(room.features),
        "exits": exits,
        "visible_characters": visible_characters,
        "shop_stock": list(session.shop_stock),
        "flags": dict(session.flags),
        "game_status": session.player.status,
    }