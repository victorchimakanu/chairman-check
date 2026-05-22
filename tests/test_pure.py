"""Unit tests for the pure-function (no-API) parts of ChairmanCheck."""

import ast

from chairmancheck.chairman import _rule_based, rank_key
from chairmancheck.evaluator import Scorecard, diff_lines
from chairmancheck.mutation import _generate_mutants
from chairmancheck.runner import _extract_code


# ---------- code extraction ----------

def test_extract_code_from_fenced_python():
    text = "Sure!\n```python\nprint('hi')\n```\nDone."
    assert _extract_code(text) == "print('hi')"


def test_extract_code_from_unmarked_fence():
    text = "```\nx = 1\n```"
    assert _extract_code(text) == "x = 1"


def test_extract_code_falls_back_to_raw_text():
    text = "print('no fence here')"
    assert _extract_code(text) == "print('no fence here')"


# ---------- diff counting ----------

def test_diff_lines_zero_on_identical():
    assert diff_lines("a\nb\n", "a\nb\n") == 0


def test_diff_lines_counts_changed_lines():
    assert diff_lines("a\nb\n", "a\nc\n") == 2


def test_diff_lines_counts_pure_addition():
    assert diff_lines("a\n", "a\nb\n") == 1


# ---------- rule-based ranking ----------

def _sc(
    model,
    passed=7,
    total=7,
    mut=0.9,
    diff=10,
    runtime_ms=100.0,
    tokens=500,
    error=None,
):
    return Scorecard(
        model=model,
        code="x = 1",
        tests_passed=passed,
        tests_total=total,
        diff_lines=diff,
        tokens=tokens,
        runtime_ms=runtime_ms,
        mutation_score=mut,
        mutants_total=10,
        mutants_killed=int(mut * 10),
        error=error,
    )


def test_rank_key_prefers_higher_pass_rate():
    high = _sc("high", passed=7, total=7)
    low = _sc("low", passed=4, total=7)
    assert rank_key(high) < rank_key(low)


def test_rank_key_breaks_tie_with_mutation_score():
    a = _sc("a", mut=0.95)
    b = _sc("b", mut=0.50)
    assert rank_key(a) < rank_key(b)


def test_rank_key_then_diff_then_time_then_tokens():
    small = _sc("small", diff=5)
    large = _sc("large", diff=20)
    assert rank_key(small) < rank_key(large)

    fast = _sc("fast", diff=5, runtime_ms=50.0)
    slow = _sc("slow", diff=5, runtime_ms=500.0)
    assert rank_key(fast) < rank_key(slow)

    cheap = _sc("cheap", diff=5, runtime_ms=100.0, tokens=300)
    pricey = _sc("pricey", diff=5, runtime_ms=100.0, tokens=900)
    assert rank_key(cheap) < rank_key(pricey)


def test_rule_based_skips_errored_candidates():
    good = _sc("good")
    bad = _sc("bad", error="boom", passed=0, total=0)
    winner, _reason = _rule_based([bad, good])
    assert winner == "good"


def test_rule_based_handles_all_errored():
    a = _sc("a", error="boom", passed=0, total=0)
    b = _sc("b", error="bust", passed=0, total=0)
    winner, reason = _rule_based([a, b])
    assert winner == "a"
    assert "errored" in reason.lower()


def test_rule_based_reason_mentions_runtime():
    good = _sc("good", runtime_ms=123.0)
    _, reason = _rule_based([good])
    assert "123ms" in reason


# ---------- mutation generation ----------

def test_mutants_are_syntactically_valid():
    source = "def add(a, b):\n    return a + b\n"
    mutants = _generate_mutants(source)
    assert len(mutants) > 0
    for _label, code in mutants:
        ast.parse(code)


def test_mutants_actually_differ_from_source():
    source = "def add(a, b):\n    return a + b\n"
    mutants = _generate_mutants(source)
    assert all(code != source for _label, code in mutants)


def test_mutants_swap_known_operators():
    source = "def add(a, b):\n    return a + b\n"
    mutants = _generate_mutants(source)
    assert any("- b" in code for _label, code in mutants)


def test_no_mutants_when_no_mutable_sites():
    source = "def noop():\n    pass\n"
    assert _generate_mutants(source) == []


def test_mutants_swap_and_or():
    source = "def both(a, b):\n    return a and b\n"
    mutants = _generate_mutants(source)
    assert any(" or " in code for _label, code in mutants)


def test_mutants_empty_strings():
    source = 'x = "hello"\n'
    mutants = _generate_mutants(source)
    assert any("''" in code or '""' in code for _label, code in mutants)


def test_mutants_empty_lists():
    source = "x = [1, 2, 3]\n"
    mutants = _generate_mutants(source)
    assert any("[]" in code for _label, code in mutants)


def test_mutants_flip_booleans():
    source = "x = True\n"
    mutants = _generate_mutants(source)
    assert any("False" in code for _label, code in mutants)
