"""Stage 1: Mock MCP server for the StockIT voice agent prototype."""

from mcp.server.fastmcp import FastMCP

from mock_mcp.models import OrderItem
from mock_mcp import services


mcp = FastMCP(
    name="StockIT Mock Inventory Server",
    instructions=(
        "You are connected to StockIT's mock inventory system. "
        "Use get_inventory to check stock levels, search_alternatives to find "
        "in-stock substitutes when something is unavailable, place_order to create "
        "an order, and get_order_status to track an existing order."
    ),
)


@mcp.tool()
def get_inventory(product_name: str) -> dict:
    """
    Check current stock for a single product by name.
    Returns product details including stock, unit, price, and category.
    """
    return services.get_inventory(product_name)


@mcp.tool()
def search_alternatives(category: str) -> dict:
    """
    Find all in-stock products in a category.
    Call this when a product is out of stock to suggest substitutes.
    """
    return services.search_alternatives(category)


@mcp.tool()
def place_order(items: list[OrderItem]) -> dict:
    """
    Place an order for one or more products.
    Validates all items before deducting inventory.
    """
    return services.place_order(items)


@mcp.tool()
def get_order_status(order_id: str) -> dict:
    """Look up the status and full details of a previously placed order."""
    return services.get_order_status(order_id)


if __name__ == "__main__":
    mcp.run(transport="stdio")
