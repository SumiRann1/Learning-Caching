from time import perf_counter, sleep

from app.local_cache import TTLCache


cache = TTLCache(maxsize=100, ttl=60)

database_queries = 0
MISSING = object()


def fetch_from_database(product_id):
    global database_queries
    database_queries += 1

    # Simulate a database operation taking 50 ms.
    sleep(0.05)
    return {
        "id": product_id,
        "name": "Mechanical Keyboard",
        "price": 2500,
    }


def get_product(product_id):
    key = f"product:{product_id}"
    result = cache.get(key, MISSING)
    if result is not MISSING:
        return result
    result = fetch_from_database(product_id)
    cache.set(key, result)
    return result


def benchmark(name, function, requests=100):
    global database_queries
    database_queries = 0
    start = perf_counter()
    for _ in range(requests):
        function(101)
    duration = perf_counter() - start
    print(f"\n{name}")
    print(f"Requests: {requests}")
    print(f"Database queries: {database_queries}")
    print(f"Total time: {duration:.4f} seconds")
    print(
        f"Average latency: "
        f"{duration / requests * 1000:.2f} ms"
    )


benchmark("Without cache", fetch_from_database)
benchmark("With cache", get_product)
print("\nCache statistics:", cache.stats())