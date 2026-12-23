from time import monotonic


class SimpleTTLCache:
    def __init__(self, ttl=60):
        self._ttl = ttl
        self._data = {}  # key -> (value, expires_at)

    def get(self, key, default=None):
        entry = self._data.get(key)
        if entry is None:
            return default

        value, expires_at = entry
        if monotonic() >= expires_at:
            del self._data[key]
            return default

        return value

    def set(self, key, value):
        self._data[key] = (value, monotonic() + self._ttl)

    def invalidate(self, key):
        self._data.pop(key, None)

    def cleanUp(self):
        self._data.clear()
