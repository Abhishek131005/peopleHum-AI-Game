
from pathlib import Path
import yaml
import pytest

from src.world_loader import load_world, WorldConfigError


WORLD_FILE = Path("last_light_spec/world.yaml")


def test_world_loads_successfully():

    world = load_world(WORLD_FILE)

    assert world.game.id == "the_last_light"
    assert len(world.rooms) == 8
    assert len(world.items) == 12
    assert len(world.doors) == 2


def test_starting_room_is_harbor():

    world = load_world(WORLD_FILE)

    assert world.starting_state.room == "harbor"


def test_initial_flags_are_false():

    world = load_world(WORLD_FILE)

    flags = world.initial_flags()

    assert flags["rope_secured"] is False
    assert flags["generator_repaired"] is False
    assert flags["beacon_lit"] is False
    assert flags["brass_door_unlocked"] is False


def test_invalid_world_path():

    with pytest.raises(WorldConfigError):
        load_world("invalid_world.yaml")


def test_unknown_exit_is_rejected(tmp_path):

    raw = yaml.safe_load(
        WORLD_FILE.read_text(encoding="utf-8")
    )

    raw["rooms"]["harbor"]["exits"]["north"] = "unknown_room"

    broken_file = tmp_path / "broken.yaml"

    broken_file.write_text(
        yaml.safe_dump(raw),
        encoding="utf-8"
    )

    with pytest.raises(WorldConfigError):
        load_world(broken_file)


def test_door_exit_mismatch_is_rejected(tmp_path):

    raw = yaml.safe_load(
        WORLD_FILE.read_text(encoding="utf-8")
    )

    raw["doors"]["archive_door"]["to"] = "generator"

    broken_file = tmp_path / "broken.yaml"

    broken_file.write_text(
        yaml.safe_dump(raw),
        encoding="utf-8"
    )

    with pytest.raises(WorldConfigError):
        load_world(broken_file)