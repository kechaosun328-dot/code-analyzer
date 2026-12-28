"""Entry point for the sample shop."""

import orders
import pricing


def main() -> None:
    """Create one sample order and print its total."""
    order = orders.create_order("keyboard", quantity=12, unit_price=79.99, tier="silver")
    print("Order total:", pricing.format_price(order["total"]))


if __name__ == "__main__":
    main()
