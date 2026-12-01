"""Run the five project-authored deterministic evaluation scenarios.

This evaluates the rule engine against the expected action structures in
last_light_spec/eval/sample_sessions.jsonl. It deliberately does not claim
LLM parsing accuracy; model quality requires a separately measured run.
"""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.actions import GameAction
from src.game_engine import GameEngine
from src.game_models import create_game_session
from src.world_loader import load_world

WORLD = load_world(ROOT / "last_light_spec" / "world.yaml")
ENGINE = GameEngine(WORLD)
FIXTURES = ROOT / "last_light_spec" / "eval" / "sample_sessions.jsonl"
OUTPUT = ROOT / "eval" / "results.json"


def action_from_fixture(record):
    args = dict(record.get("args", {}))
    if "item" in args:
        args["item_id"] = args.pop("item")
    if "character" in args:
        args["character_id"] = args.pop("character")
    return GameAction(type=record["type"], **args)


def check_state(session, expected):
    player = session.player
    actual = {
        "room": player.current_room,
        "health": player.health,
        "coins": player.coins,
        "inventory": player.inventory,
        "status": player.status,
    }
    for key, value in expected.items():
        if key == "flags":
            for flag, flag_value in value.items():
                assert session.flags[flag] is flag_value, (
                    f"flag {flag}: expected {flag_value}, got {session.flags[flag]}"
                )
        else:
            assert actual[key] == value, (
                f"{key}: expected {value!r}, got {actual[key]!r}"
            )


def main():
    scenarios = [json.loads(line) for line in FIXTURES.read_text(encoding="utf-8").splitlines() if line.strip()]
    report = {"evaluation_type": "deterministic_engine_fixtures", "scenarios": [], "passed_turns": 0, "total_turns": 0}

    for scenario in scenarios:
        session = create_game_session(WORLD, scenario["session_id"])
        scenario_result = {"session_id": scenario["session_id"], "purpose": scenario["purpose"], "turns": [], "passed": True}

        for turn_index, turn in enumerate(scenario["turns"], start=1):
            expected_actions = turn["expected_actions"]
            actions = [action_from_fixture(item) for item in expected_actions]
            result = ENGINE.execute_turn(session, actions)
            session = result.session
            errors = []

            for index, expected in enumerate(expected_actions):
                if index >= len(result.action_results):
                    errors.append(f"action {index + 1} was not attempted")
                    continue
                actual = result.action_results[index]
                if actual.success != expected["valid"]:
                    errors.append(f"action {index + 1}: expected success={expected['valid']}, got {actual.success}")
                if actual.reason != expected["reason"]:
                    errors.append(f"action {index + 1}: expected reason={expected['reason']}, got {actual.reason}")

            try:
                check_state(session, turn["expected_state"])
            except AssertionError as exc:
                errors.append(str(exc))

            passed = not errors
            scenario_result["passed"] = scenario_result["passed"] and passed
            report["total_turns"] += 1
            report["passed_turns"] += int(passed)
            scenario_result["turns"].append({
                "turn": turn_index,
                "input": turn["input"],
                "passed": passed,
                "errors": errors,
            })

        report["scenarios"].append(scenario_result)

    report["passed_scenarios"] = sum(item["passed"] for item in report["scenarios"])
    report["total_scenarios"] = len(report["scenarios"])
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if report["passed_turns"] != report["total_turns"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
