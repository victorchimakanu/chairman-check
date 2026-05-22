"""Render a Markdown scorecard suitable for posting as a PR comment."""

from .evaluator import Scorecard
from .report import short_id


def _mut_cell(s: Scorecard) -> str:
    if s.mutation_score is None:
        return "—"
    return f"{s.mutation_score:.0%} ({s.mutants_killed}/{s.mutants_total})"


def _time_cell(s: Scorecard) -> str:
    if not s.runtime_ms:
        return "—"
    return f"{s.runtime_ms:.0f}ms"


def render_markdown(
    task: str, scorecards: list[Scorecard], winner: str, reason: str
) -> str:
    lines: list[str] = []
    lines.append(f"# ChairmanCheck — {task}")
    lines.append("")
    lines.append(
        "| Model | Tests | Pass | Mutation | Diff | Time | Tokens | Verdict |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---|")
    for s in scorecards:
        if s.error:
            verdict = f"error: {s.error[:40]}"
        elif s.model == winner:
            verdict = "★ winner"
        else:
            verdict = ""
        lines.append(
            "| {model} | {tests} | {pr} | {mut} | {diff} | {time} | {tok} | {verdict} |".format(
                model=short_id(s.model),
                tests=f"{s.tests_passed}/{s.tests_total}" if s.tests_total else "—",
                pr=f"{s.pass_rate:.0%}" if s.tests_total else "—",
                mut=_mut_cell(s),
                diff=s.diff_lines,
                time=_time_cell(s),
                tok=s.tokens,
                verdict=verdict,
            )
        )
    lines.append("")
    lines.append(f"**Chairman: `{short_id(winner)}`** — {reason}")

    win = next((s for s in scorecards if s.model == winner and s.code), None)
    if win:
        lines.append("")
        lines.append("<details><summary>Winning candidate</summary>")
        lines.append("")
        lines.append("```python")
        lines.append(win.code)
        lines.append("```")
        lines.append("")
        lines.append("</details>")

    lines.append("")
    return "\n".join(lines)
