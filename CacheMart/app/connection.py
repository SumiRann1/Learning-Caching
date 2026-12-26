import asyncio
import logging
from contextlib import asynccontextmanager

from redis.exceptions import RedisError

from app.cache import make_redis_client
from app.config import SETTINGS
from app.db import make_db_pool

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    db_pool = make_db_pool()
    cache = make_redis_client()
    try:
        app.state.db = db_pool
        app.state.settings = SETTINGS
        # concurrency limiter that allows at most 10 database reads at the same time.
        app.state.db_read_slots = asyncio.Semaphore(10)
        await db_pool.open()
        logger.info("Loading Database... Databse Loaded Successfully...")

        app.state.redis = cache
        if SETTINGS.cache_enabled:
            try:
                await cache.ping()
                logger.info("Loading Cache... Cache Loaded Successfully...")
            except RedisError:
                logger.warning("Redis unavailable; starting without cache")
        yield
    finally:
        logger.info("Shutting down. Closing database pool...")
        await db_pool.close()
        logger.info("Closing Redis connection...")
        await cache.aclose()
        logger.info("Shutdown complete.")
