import psycopg
from fastapi import FastAPI, HTTPException, Response
from psycopg_pool import PoolTimeout, TooManyRequests
from redis.exceptions import RedisError

from app import db
from app.cache import get_or_set, invalidate_cache
from app.connection import lifespan
from app.state import Product, ProductInput

app = FastAPI(title="Caching Lab", lifespan=lifespan)


@app.get("/")
async def home():
    return {"message": "This is the default route for CacheMart API."}


@app.get("/health")
async def health():
    try:
        async with app.state.db.connection() as conn:
            await conn.execute("SELECT 1")
    except (psycopg.Error, PoolTimeout, TooManyRequests, OSError) as e:
        raise HTTPException(
            status_code=503, detail=f"Database connection failed: {e!s}"
        )

    cache_status = "disabled"
    if app.state.settings.cache_enabled:
        try:
            await app.state.redis.ping()
            cache_status = "healthy"
        except RedisError:
            cache_status = "unavailable"

    return {
        "status": "degraded" if cache_status == "unavailable" else "UP",
        "service": "CacheMart",
        "database": "healthy",
        "redis": cache_status,
    }


@app.get("/products", response_model=list[Product])
async def get_products():
    return await db.get_all_products(app.state.db)


@app.get("/product/{product_id}", response_model=Product)
async def get_product_by_id(product_id: int, response: Response):
    status, product = await get_or_set(
        app.state.redis,
        product_id,
        lambda: db.get_product_by_id(app.state.db, product_id),
    )
    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
            headers={"X-Cache": status},
        )
    response.headers["X-Cache"] = status
    return product


@app.put("/product/{product_id}/price", response_model=Product)
async def update_product_price(product_id: int, price: int):
    product = await db.update_price(app.state.db, product_id, price)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    await invalidate_cache(app.state.redis, product_id)
    return product


@app.put("/product/{product_id}/stock", response_model=Product)
async def update_product_stock(product_id: int, stock: int):
    product = await db.update_stock(app.state.db, product_id, stock)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    await invalidate_cache(app.state.redis, product_id)
    return product


@app.delete("/product/{product_id}", response_model=Product)
async def delete_a_product(product_id: int):
    product = await db.delete_product(app.state.db, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    await invalidate_cache(app.state.redis, product_id)
    return product


@app.post("/products", response_model=Product, status_code=201)
async def create_new_entry(data: ProductInput):
    product = await db.create_product(app.state.db, data.name, data.price, data.stock)
    await invalidate_cache(app.state.redis, product["id"])
    return product
