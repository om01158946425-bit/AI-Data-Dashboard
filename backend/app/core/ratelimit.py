"""In-memory sliding-window rate limiter (single process). Use a shared store such as Redis when running several workers."""
from __future__ import annotations

import math
import threading
import time
from collections import defaultdict, deque


class RateLimiter:
    MAX_KEYS = 50_000

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self.hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window: float) -> int | None:
        """Records an attempt. Returns None if allowed, else the seconds to wait before retrying."""
        now = self._clock()
        with self._lock:
            q = self.hits[key]
            while q and q[0] <= now - window:
                q.popleft()
            if len(q) >= limit:
                return max(1, math.ceil(q[0] + window - now))
            q.append(now)
            if len(self.hits) > self.MAX_KEYS:
                self._purge(now, window)
            return None

    def _purge(self, now: float, window: float) -> None:
        for k in [k for k, q in self.hits.items() if not q or q[-1] <= now - window]:
            del self.hits[k]
