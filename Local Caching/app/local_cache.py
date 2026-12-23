from collections import OrderedDict
from threading import Lock
from time import monotonic


class TTLCache:
    def __init__(self, maxsize=100, ttl=60, clock=monotonic):
        if maxsize <= 0 or ttl <= 0:
            raise ValueError("Invalid cache configuration")

        self._data = OrderedDict()  # key -> (value, expires_at)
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

            value, expires_at = entry
            if self._clock() >= expires_at:
                del self._data[key]
                self.misses += 1
                return default

            self._data.move_to_end(key)
            self.hits += 1
            return value

    def set(self, key, value, ttl=None):
        lifetime = self._ttl if ttl is None else ttl
        if lifetime <= 0:
            raise ValueError("TTL must be positive")

        with self._lock:
            now = self._clock()
            # Drop expired items first.
            for k in [k for k, (_, exp) in self._data.items() if now >= exp]:
                del self._data[k]

            self._data[key] = (value, now + lifetime)
            self._data.move_to_end(key)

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
                "hit_ratio": self.hits / total if total else 0,
            }
