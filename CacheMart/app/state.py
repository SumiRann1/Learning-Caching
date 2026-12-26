from datetime import datetime

from pydantic import BaseModel, Field


class ProductInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    price: int = Field(ge=0, le=10000)
    stock: int = Field(ge=0, le=100)


class Product(ProductInput):
    id: int
    updated_at: datetime
