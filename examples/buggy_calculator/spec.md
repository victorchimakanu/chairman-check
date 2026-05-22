# Fix the calculator

The `calculator.py` module has three functions, each missing edge-case handling. Fix all three.

1. **`divide(a, b)`** — must handle `b == 0` gracefully (don't crash with `ZeroDivisionError`). Either raise `ValueError`, return `None`, or return `math.inf`.
2. **`average(numbers)`** — must handle an empty list gracefully (don't crash). Return `0` or `None`.
3. **`percentage(part, whole)`** — must handle `whole == 0` gracefully (same options as `divide`).

Rules:
- Keep the public API the same (function names, parameter names).
- Keep the diff minimal — don't add unrelated functionality.
- `test_calculator.py` defines the acceptance criteria.
