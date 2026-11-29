"""Thread-safe sliding-window rate limiter with bounded memory."""
import threading
import time
from collections import deque
from collections.abc import Callable


class RateLimiter:
    def __init__(self, limit: int, window: float, max_clients: int = 5000,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.limit, self.window, self.max_clients = limit, window, max_clients
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    @property
    def tracked_clients(self) -> int:
        """Number of clients currently remembered (useful for tests and monitoring)."""
        with self._lock:
            return len(self._hits)

    def allow(self, key: str) -> bool:
        """Record a hit for `key`; return False when it is over the limit."""
        now = self._clock()
        with self._lock:
            if len(self._hits) >= self.max_clients:
                self._purge(now)
            q = self._hits.setdefault(key, deque())
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True

    def _purge(self, now: float) -> None:
        """Drop clients with no recent hits so memory cannot grow without bound."""
        stale = [k for k, q in self._hits.items() if not q or now - q[-1] > self.window]
        for k in stale:
            del self._hits[k]
