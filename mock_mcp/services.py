"""Business logic for the mock StockIT MCP server.
this file does the actual inventory and order work.
The MCP server file only exposes tools; this file decides what those tools should return."""

import difflib
import uuid
from datetime import datetime

from mock_mcp.data import INVENTORY, ORDERS
from mock_mcp.models import OrderItem

# Spoken/misheard aliases → canonical inventory key.
# Covers brand shorthand and common STT mistakes.
_PRODUCT_ALIASES: dict[str, str] = {
    "maggi": "maggi 2-minute noodles",
    "maggie": "maggi 2-minute noodles",
    "lays": "lays classic",
    "lay's": "lays classic",
    "lay": "lays classic",
    "less": "lays classic",      # common STT mishearing
    "legs": "lays classic",      # common STT mishearing
    "lace": "lays classic",      # common STT mishearing
    "kurkure": "kurkure masala",
    "coke": "coca cola",
    "cola": "coca cola",
    "good day": "good day biscuits",
    "parle": "parle-g",
    "parle g": "parle-g",
    "mother dairy": "mother dairy curd",
}

# Spoken category names → canonical category key
_CATEGORY_ALIASES: dict[str, str] = {
    "noodles": "instant_food",
    "instant noodles": "instant_food",
    "snacks": "chips",
    "wafers": "chips",
    "drinks": "beverages",
    "cold drinks": "beverages",
    "soda": "beverages",
    "soft drinks": "beverages",
    "cookies": "biscuits",
    "crackers": "biscuits",
    "dairy products": "dairy",
    "milk products": "dairy",
}


def _best_char_score(query_word: str, inv_key: str) -> float:
    """Highest character-similarity between one query word and any word in an inventory key."""
    return max(
        difflib.SequenceMatcher(None, query_word, iw).ratio()
        for iw in inv_key.split()
    )


def find_product(product_name: str) -> tuple[str | None, dict | None]:
    """
    Four-step search:
    1. Exact key match
    2. Alias lookup (brand shorthand + known STT mishearings)
    3. Word overlap (existing behaviour)
    4. Character-level fuzzy match (catches 'maggie' → 'maggi', etc.)
    """
    key = product_name.strip().lower()
    if not key:
        return None, None

    # 1. Exact key match
    if key in INVENTORY:
        return key, INVENTORY[key]

    # 2. Alias lookup
    if key in _PRODUCT_ALIASES:
        alias_key = _PRODUCT_ALIASES[key]
        if alias_key in INVENTORY:
            return alias_key, INVENTORY[alias_key]

    # 3. Word overlap
    search_words = set(key.split())
    best_key, best_item, best_overlap = None, None, 0
    for inv_key, inv_item in INVENTORY.items():
        overlap = len(search_words & set(inv_key.split()))
        if overlap > best_overlap:
            best_key, best_item, best_overlap = inv_key, inv_item, overlap

    if best_overlap > 0:
        return best_key, best_item

    # 4. Character-level fuzzy match
    # Averages the best per-word score; threshold 0.65 avoids false positives
    words = key.split()
    best_fuzzy_key, best_score = None, 0.0
    for inv_key in INVENTORY:
        score = sum(_best_char_score(w, inv_key) for w in words) / len(words)
        if score > best_score:
            best_fuzzy_key, best_score = inv_key, score

    if best_score >= 0.65:
        return best_fuzzy_key, INVENTORY[best_fuzzy_key]

    return None, None


def get_inventory(product_name: str) -> dict:
    product_key, item = find_product(product_name)
    if product_key is None or item is None:
        return {
            "found": False,
            "message": f"Product '{product_name}' not found in inventory.",
        }

    return {"found": True, **item}


def search_alternatives(category: str) -> dict:
    category_key = category.strip().lower()
    category_key = _CATEGORY_ALIASES.get(category_key, category_key)

    alternatives = [
        {
            "product_name": item["product_name"],
            "stock": item["stock"],
            "unit": item["unit"],
            "price": item["price"],
        }
        for item in INVENTORY.values()
        if item["category"] == category_key and item["stock"] > 0
    ]

    if not alternatives:
        return {
            "found": False,
            "message": f"No in-stock alternatives in category '{category}'.",
        }

    return {"found": True, "category": category_key, "alternatives": alternatives}


def place_order(items: list[OrderItem]) -> dict:
    if not items:
        return {"success": False, "message": "Order must contain at least one item."}

    validated_lines = []
    resolved_items = []
    total_price = 0.0

    for item in items:
        if item.quantity <= 0:
            return {
                "success": False,
                "message": f"Quantity for '{item.product_name}' must be greater than zero.",
            }

        product_key, product = find_product(item.product_name)
        if product_key is None or product is None:
            return {
                "success": False,
                "message": f"Product '{item.product_name}' not found.",
            }

        if product["stock"] < item.quantity:
            return {
                "success": False,
                "message": (
                    f"Insufficient stock for '{product['product_name']}'. "
                    f"Available: {product['stock']}, requested: {item.quantity}."
                ),
            }

        line_total = product["price"] * item.quantity
        total_price += line_total
        resolved_items.append((product_key, item.quantity))
        validated_lines.append(
            {
                "product_name": product["product_name"],
                "quantity": item.quantity,
                "unit_price": product["price"],
                "line_total": round(line_total, 2),
            }
        )

    for product_key, quantity in resolved_items:
        INVENTORY[product_key]["stock"] -= quantity

    order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"
    order = {
        "order_id": order_id,
        "status": "confirmed",
        "items": validated_lines,
        "total_price": round(total_price, 2),
        "placed_at": datetime.now().isoformat(),
    }
    ORDERS[order_id] = order

    return {"success": True, **order}


def get_order_status(order_id: str) -> dict:
    order_key = order_id.strip().upper()
    order = ORDERS.get(order_key)

    if order is None:
        return {
            "found": False,
            "message": f"Order '{order_id}' not found.",
        }

    return {"found": True, **order}
