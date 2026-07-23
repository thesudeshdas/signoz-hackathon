from .cart import CART_SESSION_KEY


def cart_summary(request):
    cart = request.session.get(CART_SESSION_KEY, {})
    return {"nav_cart_count": sum(int(quantity) for quantity in cart.values())}
