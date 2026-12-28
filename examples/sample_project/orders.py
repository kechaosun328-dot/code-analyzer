"""Order handling.

NOTE: this module intentionally imports ``inventory`` while ``inventory``
imports this module, forming the circular dependency that CodeGraph
should report for the sample project.
"""

import inventory
import pricing

_ORDERS: list[dict] = []


def create_order(product: str, quantity: int, unit_price: float, tier: str) -> dict:
    """Create an order, reserving stock and applying pricing rules."""
    store = inventory.Inventory()
    store.add_stock(product, quantity)
    if not store.reserve(product, quantity):
        raise ValueError(f"Not enough stock for {product!r}")
    total = pricing.apply_discount(unit_price * quantity, tier, quantity)
    order = {"product": product, "quantity": quantity, "total": total, "status": "pending"}
    _ORDERS.append(order)
    return order


def pending_orders() -> list[dict]:
    """Return all orders that have not shipped yet."""
    return [order for order in _ORDERS if order["status"] == "pending"]
