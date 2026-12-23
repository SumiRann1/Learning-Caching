from dataclasses import dataclass, replace
from threading import Lock
from time import sleep


@dataclass(frozen=True)
class Product:
    id: int
    name: str
    price: int


class ProductRepository:
    def __init__(self, delay=0.05):
        self._products = {
            1: Product(1, "Keyboard", 2500),
            2: Product(2, "Mouse", 1200),
            3: Product(3, "Monitor", 15000),
        }
        self._lock = Lock()
        self._delay = delay
        self.read_count = 0

    def get(self, product_id):
        sleep(self._delay)
        with self._lock:
            self.read_count += 1
            return self._products.get(product_id)

    def update_price(self, product_id, price):
        if price < 0:
            raise ValueError("Invalid price")
        with self._lock:
            product = self._products.get(product_id)
            if product is None:
                return None
            updated = replace(product, price=price)
            self._products[product_id] = updated
            return updated

    def create(self, product):
        with self._lock:
            if product.id in self._products:
                raise ValueError("Product already exists")
            self._products[product.id] = product
            return product
