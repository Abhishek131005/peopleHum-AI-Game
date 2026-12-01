# Evaluation

Run from the repository root:

```powershell
python eval/run_eval.py
```

The runner loads the five project-authored scenarios in `last_light_spec/eval/sample_sessions.jsonl`. It converts each expected action record into a validated `GameAction`, executes it through the deterministic engine, and checks expected success/rejection reasons and final state.

The output is written to `eval/results.json`.

**Interpretation:** this is deterministic rule-engine conformance testing. It does not call Ollama and must not be described as a measure of model parsing accuracy or overall AI accuracy.
