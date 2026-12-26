from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.config import SETTINGS


def make_db_pool():
    return AsyncConnectionPool(
        conninfo=SETTINGS.database_url,
        kwargs={"row_factory": dict_row},
        max_size=15,
    )


async def get_all_products(db, limit=20, offset=0):
    query = "SELECT * FROM products ORDER BY id LIMIT %s OFFSET %s"
    async with db.connection() as conn:
        cursor = await conn.execute(query, (limit, offset))
        return await cursor.fetchall()


async def get_product_by_id(db, product_id):
    query = "SELECT * FROM products WHERE id = %s"
    async with db.connection() as conn:
        cursor = await conn.execute(query, (product_id,))
        return await cursor.fetchone()


async def create_product(db, name, price, stock):
    query = """
        INSERT INTO products (name, price, stock)
        VALUES (%s, %s, %s)
        RETURNING *
    """
    async with db.connection() as conn:
        cursor = await conn.execute(query, (name, price, stock))
        return await cursor.fetchone()


async def update_price(db, product_id, price):
    query = """
        UPDATE products
        SET price = %s, updated_at = NOW()
        WHERE id = %s
        RETURNING *
    """
    async with db.connection() as conn:
        cursor = await conn.execute(query, (price, product_id))
        return await cursor.fetchone()


async def update_stock(db, product_id, stock):
    query = """
        UPDATE products
        SET stock = %s, updated_at = NOW()
        WHERE id = %s
        RETURNING *
    """
    async with db.connection() as conn:
        cursor = await conn.execute(query, (stock, product_id))
        return await cursor.fetchone()


async def delete_product(db, product_id):
    query = "DELETE FROM products WHERE id = %s RETURNING *"
    async with db.connection() as conn:
        cursor = await conn.execute(query, (product_id,))
        return await cursor.fetchone()
