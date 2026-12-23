from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import perf_counter

from app.local_cache import TTLCache
from app.product_service import ProductService
from app.repository import ProductRepository


REQUESTS = 20


def benchmark(coalescing):
    repository = ProductRepository(delay=0.1)
    cache = TTLCache()
    service = ProductService(repository, cache)
    barrier = Barrier(REQUESTS)

    def request():
        barrier.wait(timeout=5)
        if coalescing:
            return service.get_product(1)
        result = cache.get("product:1")

        if result is None:
            result = repository.get(1)
            cache.set("product:1", result)
        return result

    start = perf_counter()
    with ThreadPoolExecutor(max_workers=REQUESTS) as pool:
        futures = [
            pool.submit(request)
            for _ in range(REQUESTS)
        ]
        for future in futures:
            future.result(timeout=5)
    elapsed = perf_counter() - start
    print(
        f"Coalescing: {coalescing} | "
        f"DB queries: {repository.read_count} | "
        f"Time: {elapsed:.3f}s"
    )


if __name__ == "__main__":
    benchmark(coalescing=False)
    benchmark(coalescing=True)