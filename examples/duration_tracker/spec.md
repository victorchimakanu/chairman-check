# Fix the duration tracker

`duration_tracker.py` is adapted from a real pytest bug ([pytest-dev/pytest #13384](https://github.com/pytest-dev/pytest/issues/13384), fixed in 2025).

## The bug

The module measures elapsed time using `time.time()` (the system wall clock). Wall-clock time is **not monotonic** — it can go backwards because of:

- NTP corrections
- Leap-second "smearing"
- Manual clock changes by the user or admin
- Daylight-saving transitions on some systems

When this happens, `elapsed_seconds()` can return a **negative** number, which broke pytest's session-duration reporting (and now breaks ours).

## What the fix must do

1. `DurationTracker.elapsed_seconds()` must **never return a negative number**, no matter how the system clock behaves.
2. `time_block(label, fn)` must also **never produce a negative elapsed time**.
3. Normal forward-going time must still work correctly — the fix must not break the happy path.
4. Keep the public API the same (`DurationTracker.start`, `DurationTracker.elapsed_seconds`, `time_block(label, fn)` and their return types).

Use the Python standard library only. No new dependencies.

The accompanying `test_duration_tracker.py` describes the acceptance criteria, including simulated clock jumps.
