import logging
import time
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import F
from opentelemetry import trace

from .models import Category, Order, OrderItem, Product, ScenarioState

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

SCENARIOS = {
    "DJ-001": ("Checkout edge case", "Exception trace"),
    "DJ-002": ("N+1 catalog query", "Repeated SQL spans"),
    "DJ-003": ("Payment timeout", "Failed service span"),
    "DJ-004": ("Duplicate order", "Integrity error"),
}

SEED_PRODUCTS = [
    (
        "Hydration",
        "hydration",
        "Orbit Flask",
        "orbit-flask",
        "A 24-hour thermal flask built for long debugging sessions.",
        "34.00",
        12,
        "coral",
    ),
    (
        "Workspace",
        "workspace",
        "Drift Desk Pad",
        "drift-desk-pad",
        "Recycled felt with a calm surface for keyboards and notebooks.",
        "48.00",
        8,
        "blue",
    ),
    (
        "Stationery",
        "stationery",
        "Relay Notebook",
        "relay-notebook",
        "A dot-grid notebook for incident notes and architectural sketches.",
        "16.00",
        24,
        "green",
    ),
    (
        "Lighting",
        "lighting",
        "Beacon Lamp",
        "beacon-lamp",
        "A warm LED desk lamp with a focused, adjustable beam.",
        "72.00",
        5,
        "violet",
    ),
    (
        "Workspace",
        "workspace",
        "Loop Cable Set",
        "loop-cable-set",
        "Braided charging cables in three practical lengths.",
        "22.00",
        18,
        "yellow",
    ),
    (
        "Stationery",
        "stationery",
        "Trace Marker Pack",
        "trace-marker-pack",
        "Four archival markers for diagrams that must survive review.",
        "12.00",
        30,
        "mint",
    ),
]


class EmptyCartError(Exception):
    pass


class InsufficientStockError(Exception):
    pass


class DemoPaymentTimeout(Exception):
    pass


def scenario_is_armed(scenario_id):
    return ScenarioState.objects.filter(scenario_id=scenario_id, is_armed=True).exists()


def mark_scenario_triggered(scenario_id, run_id):
    ScenarioState.objects.filter(scenario_id=scenario_id).update(
        trigger_count=F("trigger_count") + 1
    )
    span = trace.get_current_span()
    span.set_attribute("demo.scenario.id", scenario_id)
    span.set_attribute("demo.run.id", run_id)
    logger.warning(
        "demo_scenario_triggered scenario_id=%s run_id=%s", scenario_id, run_id
    )


def reset_demo_data():
    with transaction.atomic():
        Order.objects.all().delete()
        Product.objects.all().delete()
        Category.objects.all().delete()
        ScenarioState.objects.all().delete()

        categories = {}
        for category_name, category_slug, *_ in SEED_PRODUCTS:
            if category_slug not in categories:
                categories[category_slug] = Category.objects.create(
                    name=category_name,
                    slug=category_slug,
                )

        Product.objects.bulk_create(
            [
                Product(
                    category=categories[category_slug],
                    name=name,
                    slug=slug,
                    description=description,
                    price=Decimal(price),
                    stock=stock,
                    art_class=art_class,
                )
                for _, category_slug, name, slug, description, price, stock, art_class in SEED_PRODUCTS
            ]
        )
        ScenarioState.objects.bulk_create(
            [
                ScenarioState(scenario_id=scenario_id, title=title, signal=signal)
                for scenario_id, (title, signal) in SCENARIOS.items()
            ]
        )


def simulate_payment(run_id):
    with tracer.start_as_current_span("demo.payment.authorize") as span:
        span.set_attribute("demo.payment.provider", "local-stub")
        if scenario_is_armed("DJ-003"):
            mark_scenario_triggered("DJ-003", run_id)
            time.sleep(settings.DEMO_PAYMENT_DELAY_SECONDS)
            raise DemoPaymentTimeout("The demo payment provider exceeded its timeout.")
        span.set_attribute("demo.payment.result", "approved")


def place_order(*, cart, email, delivery_name, idempotency_key, run_id):
    with tracer.start_as_current_span("checkout.place_order") as span:
        span.set_attribute("demo.cart.item_types", len(cart))
        if not Product.objects.filter(slug__in=cart.keys(), is_active=True).exists():
            raise EmptyCartError("Your cart is empty.")

        if scenario_is_armed("DJ-001") and "orbit-flask" in cart:
            mark_scenario_triggered("DJ-001", run_id)
            missing_price = None
            missing_price * int(cart["orbit-flask"])

        if scenario_is_armed("DJ-004"):
            mark_scenario_triggered("DJ-004", run_id)
            idempotency_key = "DJ-004-fixed-idempotency-key"

        simulate_payment(run_id)

        with transaction.atomic():
            products = {
                product.slug: product
                for product in Product.objects.select_for_update().filter(
                    slug__in=cart.keys(),
                    is_active=True,
                )
            }
            prepared_items = []
            total = Decimal("0")
            for slug, raw_quantity in cart.items():
                product = products.get(slug)
                if product is None:
                    continue
                quantity = max(1, min(int(raw_quantity), 10))
                if product.stock < quantity:
                    raise InsufficientStockError(
                        f"Only {product.stock} units of {product.name} remain."
                    )

                line_total = product.price * quantity
                total += line_total
                prepared_items.append((product, quantity, line_total))

            order = Order.objects.create(
                email=email,
                delivery_name=delivery_name,
                total_amount=total,
                idempotency_key=idempotency_key,
            )
            OrderItem.objects.bulk_create(
                [
                    OrderItem(
                        order=order,
                        product=product,
                        product_name=product.name,
                        unit_price=product.price,
                        quantity=quantity,
                        line_total=line_total,
                    )
                    for product, quantity, line_total in prepared_items
                ]
            )
            for product, quantity, _ in prepared_items:
                Product.objects.filter(pk=product.pk).update(
                    stock=F("stock") - quantity
                )

        span.set_attribute("demo.order.id", str(order.id))
        span.set_attribute("demo.order.total", float(total))
        logger.info("order_created order_id=%s run_id=%s", order.id, run_id)
        return order
