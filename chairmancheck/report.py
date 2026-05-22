from rich.console import Console
from rich.table import Table

from .evaluator import Scorecard


def short_id(model_id: str) -> str:
    """Strip the blackboxai/<provider>/ prefix for display."""
    return model_id.rsplit("/", 1)[-1]


def _mut_cell(s: Scorecard) -> str:
    if s.mutation_score is None:
        return "—"
    return f"{s.mutation_score:.0%} ({s.mutants_killed}/{s.mutants_total})"


def _time_cell(s: Scorecard) -> str:
    if not s.runtime_ms:
        return "—"
    return f"{s.runtime_ms:.0f}ms"


def render(
    task: str, scorecards: list[Scorecard], winner: str, reason: str
) -> None:
    console = Console()
    console.print()
    console.rule(f"[bold]ChairmanCheck — {task}[/bold]")

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Model", no_wrap=True)
    table.add_column("Tests", justify="right")
    table.add_column("Pass", justify="right")
    table.add_column("Mutation", justify="right")
    table.add_column("Diff", justify="right")
    table.add_column("Time", justify="right")
    table.add_column("Tokens", justify="right")
    table.add_column("Verdict")

    for s in scorecards:
        if s.error:
            verdict, style = f"error: {s.error[:30]}", "red"
        elif s.model == winner:
            verdict, style = "★ winner", "bold green"
        else:
            verdict, style = "", None

        table.add_row(
            short_id(s.model),
            f"{s.tests_passed}/{s.tests_total}" if s.tests_total else "—",
            f"{s.pass_rate:.0%}" if s.tests_total else "—",
            _mut_cell(s),
            str(s.diff_lines),
            _time_cell(s),
            str(s.tokens),
            verdict,
            style=style,
        )

    console.print(table)
    console.print(f"\n[bold]Chairman:[/bold] {short_id(winner)} — {reason}\n")
