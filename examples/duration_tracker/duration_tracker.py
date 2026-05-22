"""Tracks elapsed time for sessions and operations.

Adapted from the pytest negative-duration bug
(https://github.com/pytest-dev/pytest/issues/13384) — uses time.time()
which is not monotonic.
"""

import time


class DurationTracker:
    """Track elapsed time for a session.

    Usage:
        tracker = DurationTracker()
        tracker.start()
        # ...do work...
        elapsed = tracker.elapsed_seconds()
    """

    def __init__(self):
        self._start = None

    def start(self):
        self._start = time.time()

    def elapsed_seconds(self):
        if self._start is None:
            return 0.0
        return time.time() - self._start


def time_block(label, fn):
    """Run ``fn`` and return (label, elapsed_seconds, return_value)."""
    start = time.time()
    result = fn()
    elapsed = time.time() - start
    return label, elapsed, result
