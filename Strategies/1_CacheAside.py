from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent / "Local Caching"))
from local_cache import TTLCache

from fake_db import *

MISSING = object()

cache = TTLCache(maxsize=100, ttl=60)

def get_data(product_id):
    key = f"product:{product_id}"

    product = cache.get(key, MISSING)
    if product is not MISSING:
        return product

    product = get_product_from_db(product_id)
    cache.set(key, product)
    return product


def update_product(product_id, data):
    key = f"product:{product_id}"
    product = update_product_in_db(product_id, data)
    cache.invalidate(key)
    return product


def delete_product(product_id):
    key = f"product:{product_id}"
    product = delete_product_from_db(product_id)
    cache.invalidate(key)
    return product


if __name__ == "__main__":
    print("1. First read (miss):")
    print("  ->", get_data(101))

    print("2. Second read (hit):")
    print("  ->", get_data(101))

    print("3. Update product (DB write + invalidate):")
    update_product(101, {"price": 2200})

    print("4. Read after update (miss, gets fresh value):")
    print("  ->", get_data(101))

    print("5. Delete product (DB delete + invalidate):")
    delete_product(101)

    print("6. Read after delete (miss, caches None):")
    print("  ->", get_data(101))

    print("7. Second read after delete (hit, returns cached None):")
    print("  ->", get_data(101))

    print("\nCache stats:", cache.stats())
