# ChairmanCheck

**Picks the best AI-generated code based on evidence, not vibes.**

When you ask multiple AI models to fix the same bug, they all come back with different answers. ChairmanCheck runs real tests on each one, scores them on how robust they actually are, and picks a winner — with reasons.

## What you'll see

```
─────────── ChairmanCheck — slug_generator ───────────
 Model                    Tests   Pass   Mutation       Diff   Time    Tokens   Verdict
 claude-sonnet-4.6        11/11   100%   64% (7/11)     29     339ms   674
 gpt-5.3-codex            11/11   100%   64% (7/11)     14     265ms   503      ★ winner
 gemini-3.1-pro-preview   11/11   100%   38% (3/8)      13     276ms   3656

 Chairman: gpt-5.3-codex — All three passed every test, but Gemini's mutation
 score was much weaker (38% vs 64%) which means its code isn't really tested
 by the suite. Codex tied Claude on mutation but won on diff size, speed, and
 cost.
```

That's the whole product.

## Run it in 3 minutes

You need: Python 3.10+, [`uv`](https://docs.astral.sh/uv/) (`brew install uv` or `curl -LsSf https://astral.sh/uv/install.sh | sh`), and a Blackbox API key.

```bash
# 1. Clone
git clone https://github.com/victorchimakanu/chairman-check
cd chairman-check

# 2. Add your key
cp .env.example .env
# edit .env and paste your key (get one at https://app.blackbox.ai/dashboard)

# 3. Install + run
uv sync
uv run chairmancheck run examples/slug_generator
```

You'll see three AI models race to fix a buggy slug-generator. About 30 seconds later you get a scoreboard and a winner.

Want the result as a Markdown file you can paste into a PR comment?

```bash
uv run chairmancheck run examples/slug_generator --report out.md
```

## What the columns mean

| Column | What it tells you |
|---|---|
| **Tests** | How many of the existing tests pass after applying this model's fix. |
| **Pass** | Same thing as a percentage. |
| **Mutation** | We make small changes to the candidate's code (swap a `+` for a `-`, flip `True` to `False`, etc.) and re-run the tests. If the tests catch the change, the mutation is "killed." A high kill rate means the tests genuinely cover the code — so a 100% pass rate is real, not lucky. |
| **Diff** | How many lines this candidate changed vs the original buggy file. Smaller diff = less risky. |
| **Time** | How long the test suite took to run against this candidate's code. Slower = probably doing more work than needed. |
| **Tokens** | How many API tokens the model used to produce the fix. Cheaper is better, all else equal. |

## How the winner is picked

The Chairman (another AI) gets the full scorecard and picks. If for any reason the Chairman call fails, ChairmanCheck falls back to a strict ranking:

1. Higher **Pass** rate wins.
2. If tied, higher **Mutation** score wins.
3. If still tied, smaller **Diff** wins.
4. If still tied, faster **Time** wins.
5. If still tied, fewer **Tokens** wins.

A candidate that errored or has zero tests can never win.

## Plug in your own task

Make a folder that looks like this:

```
examples/my_task/
├── conftest.py         # one-liner that lets the tests find your code
├── source.py           # the buggy file you want fixed
├── test_source.py      # tests that describe what "fixed" means
└── spec.md             # plain-English description for the AI to read
```

Use `examples/buggy_calculator/` or `examples/slug_generator/` as a template. Then:

```bash
uv run chairmancheck run examples/my_task
```

## Useful flags

```bash
chairmancheck run <folder>                        # full pipeline (default)
chairmancheck run <folder> --no-mutation          # skip mutation testing (faster)
chairmancheck run <folder> --no-chairman          # skip the LLM judge, use rules
chairmancheck run <folder> --report out.md        # also write a Markdown report
chairmancheck run <folder> -m <model> -m <model>  # try different models
```

## Which models does it use by default?

| Role | Model |
|---|---|
| Candidate 1 | `blackboxai/anthropic/claude-sonnet-4.6` |
| Candidate 2 | `blackboxai/openai/gpt-5.3-codex` |
| Candidate 3 | `blackboxai/google/gemini-3.1-pro-preview` |
| Chairman (judge) | `blackboxai/anthropic/claude-opus-4.7` |

You can override any of them with `-m <model_id>` (repeat the flag for multiple).

## Run the tests

ChairmanCheck has its own test suite:

```bash
uv run pytest tests/
```

20 tests covering the ranking logic, code extraction, diff counting, and every mutation kind.

## How it works (one paragraph)

When you run `chairmancheck run <folder>`, it (1) reads your `spec.md` and `source.py`, (2) sends the spec to N models in parallel via the Blackbox API, (3) writes each model's fix into a temp copy of your folder and runs `pytest`, (4) for any candidate that passes all tests, generates up to 25 small AST-level mutations and re-runs the tests against each, (5) builds a scorecard per candidate, (6) sends the scorecard to the Chairman LLM for a verdict, and (7) renders a table.

## Why this exists

In early 2026, every major AI coding tool shipped "multi-agent" mode — including Blackbox's k-agents. They all ran into the same problem: when N models produce N answers, who decides which one wins? Most tools have another AI eyeball the code and pick. That's vibes.

ChairmanCheck makes the pick on evidence: real tests, real mutation scores, real cost numbers.

> "The bottleneck is no longer generation. It's verification." — Addy Osmani

## License

MIT — see [LICENSE](LICENSE).
