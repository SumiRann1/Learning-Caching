from time import perf_counter

from app.configuration import create_redis_client


REQUESTS = 10_000
BATCH_SIZE = 500
KEY = "lab:benchmark:counter"

r = create_redis_client()


def sequential():

    r.set(KEY, 0)

    start = perf_counter()

    for _ in range(REQUESTS):
        r.incr(KEY)

    elapsed = perf_counter() - start

    assert int(r.get(KEY)) == REQUESTS

    return elapsed


def pipelined():

    r.set(KEY, 0)

    start = perf_counter()

    with r.pipeline(transaction=False) as pipe:

        for i in range(REQUESTS):

            pipe.incr(KEY)

            if (i + 1) % BATCH_SIZE == 0:
                pipe.execute()

        if REQUESTS % BATCH_SIZE:
            pipe.execute()

    elapsed = perf_counter() - start

    assert int(r.get(KEY)) == REQUESTS

    return elapsed


if __name__ == "__main__":

    try:
        r.ping()

        normal = sequential()
        pipeline = pipelined()

        print(f"Sequential: {normal:.4f}s")
        print(f"Pipelined:  {pipeline:.4f}s")

        print(
            f"Sequential throughput: "
            f"{REQUESTS / normal:,.0f} ops/sec"
        )

        print(
            f"Pipeline throughput: "
            f"{REQUESTS / pipeline:,.0f} ops/sec"
        )

        print(f"Speedup: {normal / pipeline:.2f}x")

    finally:
        r.delete(KEY)
        r.close()