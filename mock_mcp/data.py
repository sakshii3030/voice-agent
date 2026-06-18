"""In-memory mock data for the StockIT MCP server."""

INVENTORY: dict[str, dict] = {
    "lays classic": {
        "product_name": "Lays Classic",
        "stock": 0,
        "unit": "packets",
        "price": 20.0,
        "category": "chips",
    },
    "balaji wafers": {
        "product_name": "Balaji Wafers",
        "stock": 50,
        "unit": "packets",
        "price": 10.0,
        "category": "chips",
    },
    "kurkure masala": {
        "product_name": "Kurkure Masala",
        "stock": 35,
        "unit": "packets",
        "price": 15.0,
        "category": "chips",
    },
    "maggi 2-minute noodles": {
        "product_name": "Maggi 2-Minute Noodles",
        "stock": 120,
        "unit": "packets",
        "price": 14.0,
        "category": "instant_food",
    },
    "yippee noodles": {
        "product_name": "Yippee Noodles",
        "stock": 80,
        "unit": "packets",
        "price": 12.0,
        "category": "instant_food",
    },
    "amul butter": {
        "product_name": "Amul Butter",
        "stock": 25,
        "unit": "packs",
        "price": 55.0,
        "category": "dairy",
    },
    "amul milk": {
        "product_name": "Amul Milk",
        "stock": 0,
        "unit": "liters",
        "price": 25.0,
        "category": "dairy",
    },
    "mother dairy curd": {
        "product_name": "Mother Dairy Curd",
        "stock": 40,
        "unit": "packs",
        "price": 45.0,
        "category": "dairy",
    },
    "coca cola": {
        "product_name": "Coca Cola",
        "stock": 60,
        "unit": "bottles",
        "price": 40.0,
        "category": "beverages",
    },
    "pepsi": {
        "product_name": "Pepsi",
        "stock": 0,
        "unit": "bottles",
        "price": 40.0,
        "category": "beverages",
    },
    "sprite": {
        "product_name": "Sprite",
        "stock": 45,
        "unit": "bottles",
        "price": 40.0,
        "category": "beverages",
    },
    "parle-g": {
        "product_name": "Parle-G",
        "stock": 100,
        "unit": "packets",
        "price": 5.0,
        "category": "biscuits",
    },
    "good day biscuits": {
        "product_name": "Good Day Biscuits",
        "stock": 60,
        "unit": "packets",
        "price": 30.0,
        "category": "biscuits",
    },
}

ORDERS: dict[str, dict] = {}
