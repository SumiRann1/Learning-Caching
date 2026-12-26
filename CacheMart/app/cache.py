import logging

import redis.asyncio as redis
from pydantic import ValidationError
from redis.exceptions import RedisError

from app.config import SETTINGS
from app.state import Product

logger = logging.getLogger(__name__)

NOT_FOUND = "__NOT_FOUND__"


def make_redis_client():
    return redis.from_url(SETTINGS.redis_url, decode_responses=True)


def cache_key(*parts):
    joined = ":".join(str(p) for p in parts)
    return f"{SETTINGS.cache_namespace}:{joined}"


async def set_cache(redis_client, product_id, product):
    if product is None:
        value = NOT_FOUND
        ttl = SETTINGS.negative_ttl
    else:
        if isinstance(product, dict):
            product = Product.model_validate(product)
        value = product.model_dump_json()
        ttl = SETTINGS.cache_ttl

    try:
        await redis_client.set(cache_key("product", product_id), value, ex=ttl)
    except RedisError as e:
        logger.error("Failed to set cache for product %d: %s", product_id, e)


async def get_cache(redis_client, product_id):
    try:
        raw = await redis_client.get(cache_key("product", product_id))
    except RedisError:
        logger.warning("Redis read failed")
        return "BYPASS", None

    if raw is None:
        return "MISS", None

    if raw == NOT_FOUND:
        return "NEGATIVE_HIT", None

    try:
        product = Product.model_validate_json(raw)
        if product.id != product_id:
            logger.error(
                "Mismatched product id: cached=%d, requested=%d",
                product.id,
                product_id,
            )
            raise ValueError("Mismatched product id")
        return "HIT", product
    except (ValidationError, ValueError) as e:
        logger.error("Failed to parse cached product %d: %s", product_id, e)
        await invalidate_cache(redis_client, product_id)
        return "MISS", None


async def invalidate_cache(redis_client, product_id):
    try:
        await redis_client.delete(cache_key("product", product_id))
        return True
    except RedisError as e:
        logger.error("Failed to invalidate cache for product %d: %s", product_id, e)
        return False


async def get_or_set(redis_client, product_id, loader):
    status, data = await get_cache(redis_client, product_id)
    if status in {"HIT", "NEGATIVE_HIT"}:
        return status, data

    data = await loader()
    if status != "BYPASS":
        await set_cache(redis_client, product_id, data)
    return status, data
