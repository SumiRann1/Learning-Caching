import random
from threading import Lock

from app.local_cache import TTLCache
from app.repository import ProductRepository


MISSING = object()


class ProductService:
    def __init__(
        self,
        repository: ProductRepository,
        cache: TTLCache,
        ttl=60,
        negative_ttl=5,
        jitter=15,
    ):
        if not 0 <= jitter < ttl:
            raise ValueError("Invalid TTL jitter")
        if negative_ttl <= 0:
            raise ValueError("Invalid negative TTL")

        self.repository = repository
        self.cache = cache
        self.ttl = ttl
        self.negative_ttl = negative_ttl
        self.jitter = jitter

        # Fixed pool of 64 locks so unrelated products don't block each other
        # and memory stays bounded regardless of how many product IDs exist.
        self._locks = [Lock() for _ in range(64)]

    def _key(self, product_id):
        # Prefix with version (v1) so schema changes can safely bust old entries.
        return f"product:v1:{product_id}"

    def _lock_for(self, key):
        return self._locks[hash(key) % len(self._locks)]

    def _positive_ttl(self):
        # Randomize expiry slightly so many keys don't expire at the exact same second.
        return self.ttl - random.randint(0, self.jitter)

    def get_product(self, product_id):
        key = self._key(product_id)

        result = self.cache.get(key, MISSING)
        if result is not MISSING:
            return result

        # Request coalescing: only one thread per lock stripe hits the DB on a miss.
        with self._lock_for(key):
            result = self.cache.get(key, MISSING)  # Double-check after lock.
            if result is not MISSING:
                return result

            result = self.repository.get(product_id)
            lifetime = self.negative_ttl if result is None else self._positive_ttl()
            self.cache.set(key, result, ttl=lifetime)
            return result

    def update_price(self, product_id, price):
        key = self._key(product_id)
        with self._lock_for(key):
            updated = self.repository.update_price(product_id, price)
            self.cache.invalidate(key)  # DB-first invalidation.
            return updated

    def create_product(self, product):
        key = self._key(product.id)
        with self._lock_for(key):
            created = self.repository.create(product)
            self.cache.invalidate(key)  # Clears any cached "not found" (None).
            return created
