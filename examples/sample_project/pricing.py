"""Pricing rules for the sample shop (a clean module with no internal imports)."""


def apply_discount(price: float, customer_tier: str, quantity: int) -> float:
    """Return the final price after tier and bulk discounts."""
    discount = 0.0
    if customer_tier == "gold":
        discount += 0.15
    elif customer_tier == "silver":
        discount += 0.10
    elif customer_tier == "bronze":
        discount += 0.05

    if quantity >= 100:
        discount += 0.10
    elif quantity >= 50:
        discount += 0.05
    elif quantity >= 10:
        discount += 0.02

    if price > 1000 and customer_tier == "gold":
        discount += 0.03

    return round(price * (1 - min(discount, 0.35)), 2)


def format_price(amount: float, currency: str = "USD") -> str:
    """Format an amount for display."""
    return f"{currency} {amount:,.2f}"
