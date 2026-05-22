# ChairmanCheck

> Verifier-first multi-agent picking for Blackbox.

Blackbox's k-agents run N models in parallel on the same task. A "Chairman" LLM then picks the winner — based on what the code *looks like*. ChairmanCheck makes it pick based on **evidence**: tests, mutation score, diff size, runtime, and token cost.

## Why this exists

> "The bottleneck is no longer generation. It's verification." — Addy Osmani

Every multi-agent coding tool that shipped in early 2026 (Blackbox k-agents, Grok Build, Windsurf, Claude Code Agent Teams, Codex CLI Agents SDK, Devin) hit the same wall: judging *which* parallel output is best, fast. ChairmanCheck is a small drop-in answer.

## Quick start

```bash
cd experiments/chairmancheck
uv sync
uv run chairmancheck run examples/buggy_calculator
uv run chairmancheck run examples/slug_generator       # the differentiating demo
```

Sample output:

```
─────────── ChairmanCheck — slug_generator ───────────
 Model                    Tests   Pass   Mutation       Diff   Time    Tokens   Verdict
 claude-sonnet-4.6        11/11   100%   72% (18/25)    29     142ms   674      ★ winner
 gpt-5.3-codex            11/11   100%   44% (11/25)    13     128ms   497
 gemini-3.1-pro-preview   11/11   100%   60% (15/25)    22     151ms   1310

 Chairman: claude-sonnet-4.6 — full pass with the strongest mutation score
 across the largest mutant pool. The extra diff lines buy meaningful robustness.
```

## The pipeline

1. **Generate** — call the Blackbox API with N different models in parallel; each returns a fixed version of the buggy file.
2. **Evaluate** — for each candidate, write it to a temp dir alongside the project's test suite, run `pytest`, time the run, count pass/fail, and measure diff lines vs. the original.
3. **Mutation-score** — for each candidate that passes its tests, generate up to 25 small AST-level mutations and rerun the test suite against each. Kill rate = how robust the candidate's logic actually is.
4. **Chair** — send the full scorecard to a Chairman LLM (default Claude Opus 4.7) and ask for a JSON verdict + one-paragraph reason. Falls back to deterministic rule-based ranking if the API call fails.
5. **Report** — print a Rich table to the terminal and optionally write a Markdown file you can paste into a PR comment.

## CLI

```bash
chairmancheck run <example_dir>
chairmancheck run <example_dir> --no-mutation     # skip mutation scoring (faster)
chairmancheck run <example_dir> --no-chairman     # rule-based ranking, no extra API call
chairmancheck run <example_dir> --report out.md   # write Markdown report for PR comment
chairmancheck run <example_dir> -m <model> -m <model> -m <model>
```

## Mutation kinds (v2)

| Kind | Example |
|---|---|
| BinOp swap | `+` ↔ `-`, `*` ↔ `//`, `/` → `*` |
| Compare swap | `==`/`!=`, `<`/`>=`, `is`/`is not`, `in`/`not in` |
| BoolOp swap | `and` ↔ `or` |
| Bool flip | `True` ↔ `False` |
| Int nudge | `n` → `n+1` |
| String empty | `"foo"` → `""` |
| Container empty | `[a, b, c]` → `[]`, `(a, b)` → `()` |

Up to 25 mutants per candidate, deterministically sampled (seeded). A high kill rate means the test suite genuinely constrains the candidate's logic.

## Ranking

| Priority | Field | Direction |
|---|---|---|
| 1 | `pass_rate` | desc |
| 2 | `mutation_score` | desc |
| 3 | `diff_lines` | asc |
| 4 | `runtime_ms` | asc |
| 5 | `tokens` | asc |

A candidate that errored or has 0 tests run cannot win.

## Add your own task

```
examples/my_task/
├── conftest.py         # sys.path shim (already done)
├── source.py           # the buggy file
├── test_source.py      # the acceptance suite
└── spec.md             # plain-English description of what to fix
```

Then `chairmancheck run examples/my_task`.

## Defaults

| Setting | Value |
|---|---|
| Candidates | `blackboxai/anthropic/claude-sonnet-4.6`, `blackboxai/openai/gpt-5.3-codex`, `blackboxai/google/gemini-3.1-pro-preview` |
| Chairman | `blackboxai/anthropic/claude-opus-4.7` |
| API base | `https://api.blackbox.ai` |
| Temperature | 0.2 (candidates), 0.0 (chairman) |
| Mutants per candidate | up to 25, seeded sample |

## Config

Reads `BLACKBOX_API_KEY` from `.env` (project root or this experiment dir).

## Tests

```bash
uv run pytest tests/
```

20 unit tests cover the pure-function parts: code extraction, diff counting, ranking logic, and every mutation kind.

## CI

GitHub Actions workflow at `.github/workflows/ci.yml` runs `uv run pytest tests/` on every push and PR.

## Blackbox Skill

`.blackbox/skills/chairmancheck/SKILL.md` registers ChairmanCheck as a Blackbox skill. Drop it into any repo and a `blackbox session` in that repo will discover it when the user runs `/multi-agent` or asks "which candidate is best."

## Roadmap

- **v3:** language adapters past Python+pytest (JS+vitest, Go+go test). Needs a `Runner` abstraction.
- **v3:** in-session `/multi-agent` integration so the Chairman uses ChairmanCheck's evidence live.
- **v3:** statement-removal and `not`-toggle mutations (require structural AST surgery rather than in-place mutation).

## License

MIT — see [LICENSE](LICENSE).
