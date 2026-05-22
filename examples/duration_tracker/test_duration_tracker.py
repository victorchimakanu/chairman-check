import time
from unittest.mock import patch

from duration_tracker import DurationTracker, time_block


# ---------- elapsed_seconds: basic correctness ----------

def test_elapsed_before_start_is_exactly_zero():
    """Pin the exact return value (catches Is → IsNot flips and constant changes)."""
    tracker = DurationTracker()
    assert tracker.elapsed_seconds() == 0.0


def test_elapsed_after_start_is_strictly_positive():
    """After start() + a real wait, elapsed must be > 0, not 0 (catches Is → IsNot)."""
    tracker = DurationTracker()
    tracker.start()
    time.sleep(0.01)
    assert tracker.elapsed_seconds() > 0


def test_elapsed_grows_over_time():
    """Two samples taken apart must be ordered (catches Sub → Add: huge values
    happen to be ordered too, but combined with the bound test below this pins it)."""
    tracker = DurationTracker()
    tracker.start()
    e1 = tracker.elapsed_seconds()
    time.sleep(0.01)
    e2 = tracker.elapsed_seconds()
    assert e2 >= e1


def test_elapsed_is_within_reasonable_bound():
    """Catches BinOp Sub → Add (which would make elapsed = monotonic() + start,
    a huge number, not a fraction of a second)."""
    tracker = DurationTracker()
    tracker.start()
    time.sleep(0.01)
    elapsed = tracker.elapsed_seconds()
    assert elapsed < 1.0, f"elapsed should be tiny, got {elapsed}"


def test_elapsed_matches_mocked_difference():
    """Pin the math exactly under controlled monotonic times."""
    tracker = DurationTracker()
    with patch("time.monotonic", return_value=100.0):
        tracker.start()
    with patch("time.monotonic", return_value=105.5):
        elapsed = tracker.elapsed_seconds()
    assert elapsed == 5.5, f"expected 5.5, got {elapsed}"


# ---------- elapsed_seconds: clock-jump safety (the original bug) ----------

def test_clock_jump_backward_does_not_produce_negative():
    tracker = DurationTracker()
    with patch("time.time", return_value=1000.0):
        tracker.start()
    with patch("time.time", return_value=999.0):
        assert tracker.elapsed_seconds() >= 0


def test_smear_second_backward_does_not_produce_negative():
    tracker = DurationTracker()
    with patch("time.time", return_value=1700000000.5):
        tracker.start()
    with patch("time.time", return_value=1700000000.4):
        assert tracker.elapsed_seconds() >= 0


# ---------- time_block ----------

def test_time_block_returns_label_value_and_elapsed():
    label, elapsed, value = time_block("compute", lambda: 42)
    assert label == "compute"
    assert value == 42
    assert elapsed >= 0


def test_time_block_elapsed_is_strictly_positive_for_real_work():
    _, elapsed, _ = time_block("wait", lambda: time.sleep(0.01))
    assert elapsed > 0


def test_time_block_elapsed_is_within_reasonable_bound():
    """Catches Sub → Add in time_block."""
    _, elapsed, _ = time_block("noop", lambda: None)
    assert elapsed < 1.0, f"trivial work should be sub-second, got {elapsed}"


def test_time_block_elapsed_matches_mocked_difference():
    times = iter([200.0, 207.25])  # start, end
    with patch("time.monotonic", side_effect=lambda: next(times)):
        _, elapsed, _ = time_block("work", lambda: None)
    assert elapsed == 7.25, f"expected 7.25, got {elapsed}"


def test_time_block_clock_jump_does_not_produce_negative():
    times = iter([2000.0, 1999.0])
    with patch("time.time", side_effect=lambda: next(times)):
        _, elapsed, _ = time_block("work", lambda: None)
    assert elapsed >= 0


def test_time_block_passes_through_return_value_unchanged():
    sentinel = {"key": [1, 2, 3]}
    _, _, returned = time_block("compute", lambda: sentinel)
    assert returned is sentinel
