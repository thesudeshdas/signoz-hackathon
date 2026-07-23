import hmac
import logging

from django.conf import settings
from django.contrib import messages
from django.db import connection
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .cart import (
    add_to_cart,
    cart_total,
    clear_cart,
    get_cart,
    remove_from_cart,
    resolve_cart,
)
from .forms import CheckoutForm, OperatorKeyForm
from .models import Order, Product, ScenarioState
from .services import (
    EmptyCartError,
    InsufficientStockError,
    SCENARIOS,
    mark_scenario_triggered,
    place_order,
    reset_demo_data,
    scenario_is_armed,
)

logger = logging.getLogger(__name__)


def _cart_context(request):
    lines = resolve_cart(get_cart(request.session))
    return {
        "cart_lines": lines,
        "cart_total": cart_total(lines),
        "cart_open": request.GET.get("cart") == "open",
    }


def catalog(request):
    n_plus_one_armed = scenario_is_armed("DJ-002")
    products = Product.objects.filter(is_active=True)
    if not n_plus_one_armed:
        products = products.select_related("category")
    else:
        mark_scenario_triggered("DJ-002", request.demo_run_id)

    context = {
        "products": products,
        "scenarios": ScenarioState.objects.all(),
        "n_plus_one_armed": n_plus_one_armed,
        **_cart_context(request),
    }
    logger.info("catalog_viewed run_id=%s", request.demo_run_id)
    return render(request, "demo/catalog.html", context)


@require_POST
def cart_add(request, product_slug):
    product = get_object_or_404(Product, slug=product_slug, is_active=True)
    if product.stock < 1:
        messages.error(request, f"{product.name} is currently out of stock.")
    else:
        add_to_cart(request.session, product.slug)
        messages.success(request, f"{product.name} was added to your cart.")
    return redirect(f"{reverse('demo:catalog')}?cart=open")


@require_POST
def cart_remove(request, product_slug):
    remove_from_cart(request.session, product_slug)
    messages.info(request, "Item removed from your cart.")
    return redirect(f"{reverse('demo:catalog')}?cart=open")


def checkout(request):
    cart = get_cart(request.session)
    lines = resolve_cart(cart)
    if not lines:
        messages.info(request, "Add a product before starting checkout.")
        return redirect("demo:catalog")

    form = CheckoutForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            order = place_order(
                cart=cart,
                email=form.cleaned_data["email"],
                delivery_name=form.cleaned_data["delivery_name"],
                idempotency_key=form.cleaned_data["idempotency_key"],
                run_id=request.demo_run_id,
            )
        except (EmptyCartError, InsufficientStockError) as exc:
            form.add_error(None, str(exc))
        else:
            order_ids = request.session.get("pulse_market_orders", [])
            request.session["pulse_market_orders"] = [str(order.id), *order_ids][:20]
            clear_cart(request.session)
            messages.success(request, f"Order {order.number} was confirmed.")
            return redirect(order)

    return render(
        request,
        "demo/checkout.html",
        {"form": form, "cart_lines": lines, "cart_total": cart_total(lines)},
    )


def order_list(request):
    order_ids = request.session.get("pulse_market_orders", [])
    orders = Order.objects.filter(pk__in=order_ids).prefetch_related("items")
    return render(request, "demo/order_list.html", {"orders": orders})


def order_detail(request, order_id):
    order_ids = request.session.get("pulse_market_orders", [])
    if str(order_id) not in order_ids:
        raise Http404
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=order_id)
    return render(request, "demo/order_detail.html", {"order": order})


def scenario_console(request):
    return render(
        request,
        "demo/scenario_console.html",
        {"scenarios": ScenarioState.objects.all(), "operator_form": OperatorKeyForm()},
    )


def _valid_operator_key(request):
    submitted_key = request.POST.get("operator_key", "")
    return hmac.compare_digest(submitted_key, settings.DEMO_OPERATOR_KEY)


@require_POST
def scenario_toggle(request, scenario_id):
    if scenario_id not in SCENARIOS:
        raise Http404
    if not _valid_operator_key(request):
        messages.error(request, "The operator key was incorrect.")
        return redirect("demo:scenario-console")

    scenario = get_object_or_404(ScenarioState, scenario_id=scenario_id)
    scenario.is_armed = not scenario.is_armed
    scenario.save(update_fields=["is_armed", "updated_at"])
    state = "armed" if scenario.is_armed else "disarmed"
    messages.success(request, f"{scenario.scenario_id} is now {state}.")
    return redirect("demo:scenario-console")


@require_POST
def demo_reset(request):
    if not _valid_operator_key(request):
        messages.error(request, "The operator key was incorrect.")
        return redirect("demo:scenario-console")

    reset_demo_data()
    clear_cart(request.session)
    request.session["pulse_market_orders"] = []
    messages.success(request, "Demo data and scenario state were restored.")
    return redirect("demo:scenario-console")


def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        logger.exception("health_check_failed")
        return JsonResponse(
            {"status": "unhealthy", "database": "unavailable"}, status=503
        )

    return JsonResponse({"status": "ok", "database": "available"})
