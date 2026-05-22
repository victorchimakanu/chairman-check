import asyncio
from pathlib import Path

import click

from .chairman import pick_winner
from .evaluator import evaluate
from .markdown_report import render_markdown
from .report import render
from .runner import run_candidates


@click.group()
def main() -> None:
    """ChairmanCheck — verifier-first multi-agent picking for Blackbox."""


@main.command()
@click.argument(
    "example_dir", type=click.Path(exists=True, file_okay=False, path_type=Path)
)
@click.option(
    "--target",
    default=None,
    help="Source file to fix (auto-detected if omitted).",
)
@click.option(
    "--spec", default="spec.md", help="Spec filename inside the example dir."
)
@click.option(
    "--models",
    "-m",
    multiple=True,
    help="Override candidate models (repeatable).",
)
@click.option(
    "--no-chairman",
    is_flag=True,
    help="Skip the LLM chairman; use rule-based ranking.",
)
@click.option(
    "--no-mutation",
    is_flag=True,
    help="Skip mutation scoring (faster, less evidence).",
)
@click.option(
    "--report",
    "report_path",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Also write a Markdown report to this path (suitable for PR comments).",
)
def run(
    example_dir: Path,
    target: str | None,
    spec: str,
    models: tuple,
    no_chairman: bool,
    no_mutation: bool,
    report_path: Path | None,
) -> None:
    """Run candidates on an example directory and pick a winner."""
    example_dir = example_dir.resolve()
    spec_text = (example_dir / spec).read_text()

    if target is None:
        srcs = [
            p
            for p in example_dir.glob("*.py")
            if not p.name.startswith("test_") and p.name != "conftest.py"
        ]
        if not srcs:
            raise click.ClickException("No target .py file found.")
        target = srcs[0].name

    source_path = example_dir / target
    model_list = list(models) if models else None

    click.echo(f"→ Generating candidates for {target}...")
    cands = asyncio.run(run_candidates(spec_text, source_path, model_list))

    click.echo(
        f"→ Evaluating {len(cands)} candidates"
        + ("..." if no_mutation else " (with mutation scoring)...")
    )
    scorecards = [
        evaluate(c, example_dir, target, run_mutations=not no_mutation)
        for c in cands
    ]

    click.echo("→ Picking winner...")
    winner, reason = asyncio.run(
        pick_winner(scorecards, use_llm=not no_chairman)
    )

    render(
        task=example_dir.name,
        scorecards=scorecards,
        winner=winner,
        reason=reason,
    )

    if report_path is not None:
        md = render_markdown(
            task=example_dir.name,
            scorecards=scorecards,
            winner=winner,
            reason=reason,
        )
        report_path.write_text(md)
        click.echo(f"→ Markdown report written to {report_path}")


if __name__ == "__main__":
    main()
