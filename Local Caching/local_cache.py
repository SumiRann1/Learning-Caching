from collections import OrderedDict
from dataclasses import dataclass
from threading import Lock
from time import monotonic
from typing import Any, Callable


@dataclass
class CacheEntry:
    value: Any
    expires_at: float


class TTLCache:

    def __init__(self, maxsize=100, ttl=60, clock=monotonic):
        if maxsize <= 0 or ttl <= 0:
            raise ValueError("Invalid cache configuration")

        self._data = OrderedDict()
        self._maxsize = maxsize
        self._ttl = ttl
        self._clock = clock
        self._lock = Lock()

        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def get(self, key, default=None):
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                self.misses += 1
                return default
            if self._clock() >= entry.expires_at:
                del self._data[key]
                self.misses += 1
                return default
            self._data.move_to_end(key)
            self.hits += 1
            return entry.value

    def set(self, key, value):
        with self._lock:
            now = self._clock()
            # Remove expired entries first.
            expired = [
                k for k, entry in self._data.items()
                if now >= entry.expires_at
            ]
            for k in expired:
                del self._data[k]
            self._data[key] = CacheEntry(value=value, expires_at=now + self._ttl)
            self._data.move_to_end(key)
            # Evict the least recently used entry.
            if len(self._data) > self._maxsize:
                self._data.popitem(last=False)
                self.evictions += 1

    def invalidate(self, key):
        with self._lock:
            self._data.pop(key, None)

    def clear(self):
        with self._lock:
            self._data.clear()

    def stats(self):
        with self._lock:
            total = self.hits + self.misses
            return {
                "hits": self.hits,
                "misses": self.misses,
                "evictions": self.evictions,
                "hit_ratio": (
                    self.hits / total if total else 0
                ),
            }