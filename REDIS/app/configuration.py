import os
import redis


def create_redis_client():

    return redis.Redis.from_url(
        os.getenv(
            "REDIS_URL",
            "redis://127.0.0.1:6379/0",
        ),
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
        max_connections=20,
        health_check_interval=30,
    )


import json


r = create_redis_client()

product = {
    "id": 101,
    "name": "Keyboard",
    "price": 2500,
}

r.set(
    "lab:product:101",
    json.dumps(product),
    ex=6,
)

data = {
    "id": 102,
    "name": "Mouse",
    "price": 1000,
}

r.set("lab:product:102", json.dumps(data))

raw = r.get("lab:product:102")
if raw is not None:
    print(json.loads(raw))

raw = r.get("lab:product:101")
if raw is not None:
    print(json.loads(raw))
else:
    print("Key not found")


r.close()