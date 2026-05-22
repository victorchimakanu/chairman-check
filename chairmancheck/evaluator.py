import difflib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from .mutation import score_mutations
from .runner import Candidate

_COUNT_PASSED = re.compile(r"(\d+) passed")
_COUNT_FAILED = re.compile(r"(\d+) failed")
_COUNT_ERRORS = re.compile(r"(\d+) error")


@dataclass
class Scorecard:
    model: str
    code: str
    tests_passed: int
    tests_total: int
    diff_lines: int
    tokens: int
    runtime_ms: float = 0.0
    mutation_score: float | None = None
    mutants_total: int = 0
    mutants_killed: int = 0
    error: str | None = None

    @property
    def pass_rate(self) -> float:
        return self.tests_passed / self.tests_total if self.tests_total else 0.0


def diff_lines(original: str, candidate: str) -> int:
    diff = difflib.unified_diff(
        original.splitlines(), candidate.splitlines(), n=0, lineterm=""
    )
    return sum(
        1
        for ln in diff
        if ln.startswith(("+", "-")) and not ln.startswith(("+++", "---"))
    )


def _run_pytest(workdir: Path) -> tuple[int, int, float]:
    start = time.monotonic()
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider"],
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=90,
    )
    elapsed = (time.monotonic() - start) * 1000
    out = result.stdout + "\n" + result.stderr
    passed = sum(int(m.group(1)) for m in _COUNT_PASSED.finditer(out))
    failed = sum(int(m.group(1)) for m in _COUNT_FAILED.finditer(out))
    errored = sum(int(m.group(1)) for m in _COUNT_ERRORS.finditer(out))
    return passed, passed + failed + errored, elapsed


def evaluate(
    candidate: Candidate,
    example_dir: Path,
    target_file: str,
    run_mutations: bool = True,
) -> Scorecard:
    if candidate.error or not candidate.code:
        return Scorecard(
            model=candidate.model,
            code=candidate.code,
            tests_passed=0,
            tests_total=0,
            diff_lines=0,
            tokens=candidate.tokens,
            error=candidate.error or "no code returned",
        )

    original = (example_dir / target_file).read_text()

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for item in example_dir.iterdir():
            if item.is_file():
                shutil.copy(item, work / item.name)
        (work / target_file).write_text(candidate.code)
        try:
            passed, total, elapsed = _run_pytest(work)
        except subprocess.TimeoutExpired:
            return Scorecard(
                model=candidate.model,
                code=candidate.code,
                tests_passed=0,
                tests_total=0,
                diff_lines=diff_lines(original, candidate.code),
                tokens=candidate.tokens,
                error="pytest timed out",
            )

    card = Scorecard(
        model=candidate.model,
        code=candidate.code,
        tests_passed=passed,
        tests_total=total,
        diff_lines=diff_lines(original, candidate.code),
        tokens=candidate.tokens,
        runtime_ms=elapsed,
    )

    if run_mutations and total > 0 and passed == total:
        result = score_mutations(candidate.code, example_dir, target_file)
        card.mutation_score = result.score
        card.mutants_total = result.total
        card.mutants_killed = result.killed

    return card
