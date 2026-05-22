"""AST-based mutation scoring.

For a given candidate file we generate up to MAX_MUTANTS small variants and
run the test suite against each. A mutant is "killed" when at least one
test fails. High kill rate means the tests genuinely constrain the
candidate's logic — a high pass rate is meaningful rather than accidental.

Supported mutations (v2):
- BinOp swap          : + ↔ -, * ↔ //, / → *, % → *
- Compare swap        : ==/!=, </>= , >/<=, is/is not, in/not in
- BoolOp swap         : and ↔ or
- Bool constant flip  : True ↔ False
- Int constant nudge  : n → n+1
- String emptying     : "foo" → ""
- List/tuple emptying : [a, b, c] → [], (a, b) → ()
"""

from __future__ import annotations

import ast
import copy
import random
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

MAX_MUTANTS = 25

_BIN_SWAPS: dict[type[ast.AST], list[type[ast.AST]]] = {
    ast.Add: [ast.Sub],
    ast.Sub: [ast.Add],
    ast.Mult: [ast.FloorDiv],
    ast.Div: [ast.Mult],
    ast.FloorDiv: [ast.Mult],
    ast.Mod: [ast.Mult],
}
_CMP_SWAPS: dict[type[ast.AST], list[type[ast.AST]]] = {
    ast.Eq: [ast.NotEq],
    ast.NotEq: [ast.Eq],
    ast.Lt: [ast.GtE],
    ast.Gt: [ast.LtE],
    ast.LtE: [ast.Gt],
    ast.GtE: [ast.Lt],
    ast.Is: [ast.IsNot],
    ast.IsNot: [ast.Is],
    ast.In: [ast.NotIn],
    ast.NotIn: [ast.In],
}
_BOOL_SWAPS: dict[type[ast.AST], type[ast.AST]] = {
    ast.And: ast.Or,
    ast.Or: ast.And,
}


@dataclass
class MutationResult:
    total: int
    killed: int

    @property
    def score(self) -> float:
        return self.killed / self.total if self.total else 0.0


def _possible_mutations(node: ast.AST):
    """Yield (label, apply_fn) pairs for every mutation applicable to this node."""
    if isinstance(node, ast.BinOp):
        for new_cls in _BIN_SWAPS.get(type(node.op), []):
            yield (
                f"binop {type(node.op).__name__}->{new_cls.__name__}",
                lambda n=node, c=new_cls: setattr(n, "op", c()),
            )
    elif isinstance(node, ast.Compare):
        for i, op in enumerate(node.ops):
            for new_cls in _CMP_SWAPS.get(type(op), []):
                yield (
                    f"cmp[{i}] {type(op).__name__}->{new_cls.__name__}",
                    lambda n=node, idx=i, c=new_cls: n.ops.__setitem__(idx, c()),
                )
    elif isinstance(node, ast.BoolOp):
        new_cls = _BOOL_SWAPS.get(type(node.op))
        if new_cls is not None:
            yield (
                f"boolop {type(node.op).__name__}->{new_cls.__name__}",
                lambda n=node, c=new_cls: setattr(n, "op", c()),
            )
    elif isinstance(node, ast.Constant):
        if isinstance(node.value, bool):
            new_val = not node.value
            yield (
                f"bool {node.value}->{new_val}",
                lambda n=node, v=new_val: setattr(n, "value", v),
            )
        elif isinstance(node.value, int):
            new_val = node.value + 1
            yield (
                f"int {node.value}->{new_val}",
                lambda n=node, v=new_val: setattr(n, "value", v),
            )
        elif isinstance(node.value, str) and node.value:
            preview = node.value[:15].replace("\n", "\\n")
            yield (
                f"str '{preview}'->''",
                lambda n=node: setattr(n, "value", ""),
            )
    elif isinstance(node, ast.List) and node.elts:
        yield (
            f"list len {len(node.elts)}->0",
            lambda n=node: n.elts.clear(),
        )
    elif isinstance(node, ast.Tuple) and node.elts:
        yield (
            f"tuple len {len(node.elts)}->0",
            lambda n=node: n.elts.clear(),
        )


def _generate_mutants(source: str, seed: int = 42) -> list[tuple[str, str]]:
    """Return up to MAX_MUTANTS (label, mutated_source) pairs."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    for i, n in enumerate(ast.walk(tree)):
        n._tag = i  # type: ignore[attr-defined]

    sites: list[tuple[int, str]] = []
    for orig in ast.walk(tree):
        for label, _fn in _possible_mutations(orig):
            sites.append((orig._tag, label))  # type: ignore[attr-defined]

    if not sites:
        return []

    rng = random.Random(seed)
    if len(sites) > MAX_MUTANTS:
        sites = rng.sample(sites, MAX_MUTANTS)

    mutants: list[tuple[str, str]] = []
    for tag, label in sites:
        new_tree = copy.deepcopy(tree)
        target = next(
            (n for n in ast.walk(new_tree) if getattr(n, "_tag", None) == tag),
            None,
        )
        if target is None:
            continue
        for lbl, fn in _possible_mutations(target):
            if lbl == label:
                fn()
                break
        else:
            continue
        try:
            mutants.append((label, ast.unparse(new_tree)))
        except Exception:
            continue
    return mutants


def score_mutations(
    candidate_code: str,
    example_dir: Path,
    target_file: str,
    timeout_per_mutant: int = 30,
) -> MutationResult:
    """Run the test suite against generated mutants. Return kill rate."""
    mutants = _generate_mutants(candidate_code)
    if not mutants:
        return MutationResult(total=0, killed=0)

    killed = 0
    for _label, mutated_source in mutants:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for item in example_dir.iterdir():
                if item.is_file():
                    shutil.copy(item, work / item.name)
            (work / target_file).write_text(mutated_source)
            try:
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "pytest",
                        "-q",
                        "--tb=no",
                        "-x",
                        "-p",
                        "no:cacheprovider",
                    ],
                    cwd=work,
                    capture_output=True,
                    text=True,
                    timeout=timeout_per_mutant,
                )
            except subprocess.TimeoutExpired:
                killed += 1
                continue
            if result.returncode != 0:
                killed += 1
    return MutationResult(total=len(mutants), killed=killed)
