from dataclasses import dataclass
from decimal import Decimal

from .models import Product

CART_SESSION_KEY = "pulse_market_cart"


@dataclass(frozen=True)
class CartLine:
    product: Product
    quantity: int
    line_total: Decimal


def get_cart(session):
    return session.get(CART_SESSION_KEY, {})


def add_to_cart(session, product_slug, quantity=1):
    cart = get_cart(session).copy()
    cart[product_slug] = min(int(cart.get(product_slug, 0)) + quantity, 10)
    session[CART_SESSION_KEY] = cart
    session.modified = True


def remove_from_cart(session, product_slug):
    cart = get_cart(session).copy()
    cart.pop(product_slug, None)
    session[CART_SESSION_KEY] = cart
    session.modified = True


def clear_cart(session):
    session[CART_SESSION_KEY] = {}
    session.modified = True


def resolve_cart(cart):
    products = {
        product.slug: product
        for product in Product.objects.filter(
            slug__in=cart.keys(), is_active=True
        ).select_related("category")
    }
    lines = []
    for slug, raw_quantity in cart.items():
        product = products.get(slug)
        if product is None:
            continue
        quantity = max(1, min(int(raw_quantity), 10))
        lines.append(CartLine(product, quantity, product.price * quantity))
    return lines


def cart_total(lines):
    return sum((line.line_total for line in lines), Decimal("0"))
