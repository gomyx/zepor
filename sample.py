"""Orders: totals with tax."""
import json
from store import load_rows

TAX = 0.2


def total(order):
    return sum(i["price"] for i in order["items"]) * (1 + TAX)
