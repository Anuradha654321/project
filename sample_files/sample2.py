"""Order processing helpers used by the sample reporting pipeline."""
import asyncio
from dataclasses import dataclass


@dataclass
class Order:
    """A customer order."""
    order_id: int
    amount: float


def apply_discount(amount: float, percent: float) -> float:
    """Return the amount reduced by the given percentage."""
    return amount * (1 - percent / 100)


def build_invoice(customer, items, tax, discount, currency, notes, priority):
    lines = []
    subtotal = 0
    for item in items:
        name = item['name']
        qty = item['qty']
        price = item['price']
        if qty <= 0:
            continue
        line_total = qty * price
        subtotal += line_total
        lines.append(f"{name} x{qty} = {line_total}")
    if discount:
        subtotal = apply_discount(subtotal, discount)
    tax_amount = subtotal * tax
    grand_total = subtotal + tax_amount
    header = f"Invoice for {customer}"
    footer = f"Total {grand_total:.2f} {currency}"
    if priority == 'high':
        header = header.upper()
    if notes:
        lines.append(f"Notes: {notes}")
    lines.append(f"Subtotal: {subtotal:.2f}")
    lines.append(f"Tax: {tax_amount:.2f}")
    lines.append(f"Discount applied: {bool(discount)}")
    lines.append(f"Item count: {len(items)}")
    lines.append(f"Customer length: {len(customer)}")
    lines.append(f"Currency: {currency}")
    lines.append(f"Priority: {priority}")
    lines.append("-" * 20)
    lines.append("Thank you for your business")
    lines.append("Please retain this invoice")
    lines.append("Payment due within 30 days")
    lines.append("All amounts are inclusive of tax")
    lines.append("Contact support for queries")
    lines.append("Returns accepted within 14 days")
    lines.append("Warranty terms apply")
    lines.append("Keep this document safe")
    lines.append("-" * 20)
    lines.append(header)
    lines.append(footer)
    return "\n".join([header] + lines + [footer])


def format_money(value, symbol='$'):
    """Format a number as money."""
    return f"{symbol}{value:,.2f}"


async def fetch_status(order_id):
    await asyncio.sleep(0)
    return {'order_id': order_id, 'status': 'shipped'}


class OrderBook:
    """Keeps orders in memory."""

    def __init__(self):
        self.orders = []

    def add(self, order):
        self.orders.append(order)

    def total(self) -> float:
        return sum(o.amount for o in self.orders)


if __name__ == "__main__":
    book = OrderBook()
    book.add(Order(1, 10.0))
    print(format_money(book.total()))
