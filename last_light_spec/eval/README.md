# Evaluation fixtures

`sample_sessions.jsonl` contains five project-authored evaluation scenarios. Each line is one JSON object with `session_id`, `purpose`, and ordered `turns`. Each turn records a natural-language input, expected parsed/executed actions, and expected state fields.

**Important:** The candidate brief's starter-kit evaluation schema was not available because no starter kit was supplied. This JSONL schema is therefore project-defined and must be adapted if the evaluator specifies a different schema. These fixtures are test cases, not measured evaluation results.
