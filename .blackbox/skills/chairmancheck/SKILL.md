---
name: chairmancheck
description: When multiple agents (k-agents or manual parallel runs) have produced candidate diffs for the same task, evaluate them with real tests, mutation scoring, diff size, and token cost before picking a winner. Use whenever the user runs /multi-agent, compares model outputs, or asks "which one is best" across parallel candidates.
---

# ChairmanCheck

When parallel agents produce competing implementations for the same task, do not pick the winner by code inspection. Run the evidence pipeline.

## Pipeline

1. Each candidate's code lives on its own git worktree (or in a separate file).
2. For each candidate: in an isolated copy of the project, replace the target file with the candidate's version and run the existing test suite.
3. For each candidate that passes its tests fully: run AST-based mutation scoring on the candidate file to measure how robust the logic actually is.
4. Build a scorecard per candidate: `(tests_passed, tests_total, pass_rate, mutation_score, diff_lines, tokens, error)`.
5. Rank by: pass_rate desc → mutation_score desc → diff_lines asc → tokens asc. Errored or 0-test candidates cannot win.
6. Output a Markdown report with the verdict and the Chairman's one-paragraph reasoning.

## Tooling

The `chairmancheck` CLI lives at `experiments/chairmancheck/`. From that directory:

```bash
uv run chairmancheck run <example_dir>                  # full pipeline
uv run chairmancheck run <example_dir> --no-mutation    # faster, less evidence
uv run chairmancheck run <example_dir> --no-chairman    # rule-based ranking only
uv run chairmancheck run <example_dir> --report out.md  # write Markdown for PR comment
uv run chairmancheck run <example_dir> -m blackboxai/anthropic/claude-opus-4.7 -m blackboxai/openai/gpt-5.3-codex
```

An `<example_dir>` is a folder containing:

- `<source>.py` — the buggy / target file
- `test_<source>.py` — the acceptance test suite
- `conftest.py` — `sys.path` shim so tests can import from the dir
- `spec.md` — plain-English description of what to fix

## When to apply

- Use whenever `/multi-agent` produces N candidate diffs.
- Use when the user manually ran the same task on multiple models and wants to know which to keep.
- Skip when there's only one candidate.

## Best practices

- Tests must be meaningful — mutation score is what tells you they are. If mutation score is low, write more tests before trusting the verdict.
- For tied pass rates and diffs, mutation score is the tiebreaker. Token cost is the last tiebreaker.
- Save the scorecard alongside the merged PR. Over time it builds a calibration set for which model wins on which task shape.
