import json
import re

from .api import BlackboxClient, BlackboxError
from .config import DEFAULT_CHAIRMAN
from .evaluator import Scorecard

SYSTEM = """You are the Chairman. Multiple AI coders attempted the same task.
You will receive a scorecard for each attempt. Pick the best candidate and explain why in one short paragraph.

Hard requirements:
- A candidate that errored or has 0 tests run cannot win.
- Rank preference, strongest first:
    1. higher pass_rate
    2. higher mutation_score (more robust logic)
    3. smaller diff_lines (less risk)
    4. faster runtime_ms (tests run faster — leaner implementation)
    5. fewer tokens (lower API cost)
- Treat mutation_score below 0.5 as weakly defensible; above 0.7 as solid evidence.

Output ONLY a JSON object: {"winner": "<model>", "reason": "<one paragraph>"}."""

_JSON_BLOCK = re.compile(r"\{.*\}", re.DOTALL)


def rank_key(s: Scorecard) -> tuple:
    """Lower is better. Sort scorecards ascending by this key."""
    return (
        -s.pass_rate,
        -(s.mutation_score or 0.0),
        s.diff_lines,
        s.runtime_ms,
        s.tokens,
    )


def _rule_based(scorecards: list[Scorecard]) -> tuple[str, str]:
    valid = [s for s in scorecards if s.error is None and s.tests_total > 0]
    if not valid:
        return scorecards[0].model, "All candidates errored; defaulting to first."
    valid.sort(key=rank_key)
    w = valid[0]
    mut = (
        f", mutation {w.mutation_score:.0%}"
        if w.mutation_score is not None
        else ""
    )
    return (
        w.model,
        f"Pass rate {w.tests_passed}/{w.tests_total}{mut}, "
        f"diff {w.diff_lines} lines, {w.runtime_ms:.0f}ms, {w.tokens} tokens.",
    )


async def pick_winner(
    scorecards: list[Scorecard], use_llm: bool = True
) -> tuple[str, str]:
    if not use_llm:
        return _rule_based(scorecards)

    rows = [
        {
            "model": s.model,
            "tests_passed": s.tests_passed,
            "tests_total": s.tests_total,
            "pass_rate": round(s.pass_rate, 3),
            "mutation_score": (
                round(s.mutation_score, 3) if s.mutation_score is not None else None
            ),
            "mutants_killed": s.mutants_killed,
            "mutants_total": s.mutants_total,
            "diff_lines": s.diff_lines,
            "runtime_ms": round(s.runtime_ms, 1),
            "tokens": s.tokens,
            "error": s.error,
        }
        for s in scorecards
    ]
    prompt = (
        "Scorecards:\n```json\n"
        + json.dumps(rows, indent=2)
        + '\n```\n\nRespond as JSON: {"winner": "<model>", "reason": "<one paragraph>"}'
    )

    try:
        client = BlackboxClient()
        text, _ = await client.text(
            model=DEFAULT_CHAIRMAN,
            system=SYSTEM,
            prompt=prompt,
            temperature=0.0,
            max_tokens=400,
        )
        m = _JSON_BLOCK.search(text)
        if m:
            data = json.loads(m.group(0))
            return data["winner"], data["reason"]
    except (BlackboxError, json.JSONDecodeError, KeyError):
        pass

    return _rule_based(scorecards)
