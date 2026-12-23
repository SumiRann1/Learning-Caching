# In-memory mock database for demonstration.
_DB = {
    101: {"id": 101, "name": "Mechanical Keyboard", "price": 2500},
    102: {"id": 102, "name": "Wireless Mouse", "price": 1200},
}


def get_product_from_db(product_id):
    print(f"  [DB] SELECT product:{product_id}")
    product = _DB.get(product_id)
    return dict(product) if product is not None else None


def update_product_in_db(product_id, data):
    print(f"  [DB] UPDATE product:{product_id} -> {data}")
    if product_id not in _DB:
        return None
    _DB[product_id] = {**_DB[product_id], **data}
    return dict(_DB[product_id])


def delete_product_from_db(product_id):
    print(f"  [DB] DELETE product:{product_id}")
    return _DB.pop(product_id, None)
