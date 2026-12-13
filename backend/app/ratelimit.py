"""Tiny in-memory limiter for failed sign-ins (brute-force protection).

It remembers recent failures per key (client address + email). After `max_failures` inside
`window_seconds` the key is blocked until the oldest failure ages out. A successful login
clears the key.

Limits: the memory belongs to one server process, so it resets on restart and is not shared
between several workers or serverless instances. It still stops casual guessing; for a large
deployment use a shared store such as Redis.
"""
import time
from collections import defaultdict, deque
from threading import Lock


class FailureLimiter:
    def __init__(self, max_failures: int = 5, window_seconds: int = 15 * 60):
        self.max_failures = max_failures
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, key: str, now: float) -> deque:
        hits = self._hits[key]
        while hits and now - hits[0] >= self.window:
            hits.popleft()
        if not hits:
            self._hits.pop(key, None)
        return hits

    def blocked_for(self, key: str) -> int:
        """Seconds the caller must wait, or 0 if it may try."""
        now = time.monotonic()
        with self._lock:
            hits = self._prune(key, now)
            if len(hits) >= self.max_failures:
                return max(1, int(self.window - (now - hits[0])))
            return 0

    def record_failure(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            self._prune(key, now)
            self._hits[key].append(now)
            if len(self._hits) > 10_000:  # keep memory bounded
                for k in list(self._hits)[:1000]:
                    self._prune(k, now)

    def reset(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._hits.clear()
            else:
                self._hits.pop(key, None)


login_limiter = FailureLimiter()
