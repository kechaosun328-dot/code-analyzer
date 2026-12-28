"""Inventory tracking.

NOTE: this module intentionally imports ``orders`` while ``orders``
imports this module. That circular dependency exists on purpose so
CodeGraph has a real cycle to detect in the sample report.
"""

import orders


class Inventory:
    """Tracks stock levels for products."""

    def __init__(self) -> None:
        self._stock: dict[str, int] = {}

    def add_stock(self, product: str, quantity: int) -> None:
        """Increase stock for a product."""
        self._stock[product] = self._stock.get(product, 0) + quantity

    def reserve(self, product: str, quantity: int) -> bool:
        """Reserve stock if enough is available."""
        if self._stock.get(product, 0) >= quantity:
            self._stock[product] -= quantity
            return True
        return False

    def pending_order_count(self) -> int:
        """Ask the orders module how many orders are waiting (the cycle!)."""
        return len(orders.pending_orders())
