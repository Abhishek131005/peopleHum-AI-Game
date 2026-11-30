# The Last Light — Game specification package

This package contains the original game-world specification and evaluation fixtures for the PeopleHum AI Game Master assessment.

## Files
- `world.yaml`: rooms, exits, items, shop, doors, puzzle definitions and end conditions.
- `RULES.md`: executable game rules and state invariants.
- `walkthrough.txt`: intended winning route, including inventory-capacity planning.
- `DECISIONS.md`: rationale for major engineering decisions.
- `eval/sample_sessions.jsonl`: five project-authored evaluation scenarios.

## Provenance and scope
No candidate-specific starter kit or `RULES.md` was supplied. The detailed world, item catalogue, prices, health values, hazards and puzzle mechanics in this package are original project decisions, not claims about requirements stated by PeopleHum. The eight supported action categories and assessment-facing API contract should continue to follow the candidate brief.

## Before implementation
1. Validate `world.yaml` references and item conservation at startup.
2. Implement deterministic rule-engine tests for every rule in `RULES.md`.
3. Simulate `walkthrough.txt` end-to-end and correct any mismatch.
4. Adapt the JSONL evaluation schema if the assessor supplies a required format.
5. Do not report evaluation metrics until tests have actually been run.
