import uuid

from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.urls import reverse

from .cart import CART_SESSION_KEY
from .models import Order, Product, ScenarioState
from .services import DemoPaymentTimeout, reset_demo_data


class PulseMarketFlowTests(TestCase):
    def setUp(self):
        reset_demo_data()

    def add_product(self, slug="orbit-flask"):
        return self.client.post(reverse("demo:cart-add", kwargs={"product_slug": slug}))

    def checkout_payload(self, idempotency_key=None):
        return {
            "email": "demo-user@example.test",
            "delivery_name": "Anmol Demo",
            "idempotency_key": idempotency_key or str(uuid.uuid4()),
        }

    def test_catalog_lists_seeded_products_and_scenarios(self):
        response = self.client.get(reverse("demo:catalog"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pulse Market")
        self.assertContains(response, "Orbit Flask")
        self.assertContains(response, "DJ-001")
        self.assertEqual(
            response["X-Demo-Run-ID"], str(uuid.UUID(response["X-Demo-Run-ID"]))
        )

    def test_cart_adds_and_removes_a_product_in_the_session(self):
        add_response = self.add_product()

        self.assertRedirects(add_response, f"{reverse('demo:catalog')}?cart=open")
        self.assertEqual(self.client.session[CART_SESSION_KEY], {"orbit-flask": 1})

        remove_response = self.client.post(
            reverse("demo:cart-remove", kwargs={"product_slug": "orbit-flask"})
        )
        self.assertRedirects(remove_response, f"{reverse('demo:catalog')}?cart=open")
        self.assertEqual(self.client.session[CART_SESSION_KEY], {})

    def test_checkout_creates_an_order_and_decrements_stock(self):
        self.add_product()
        product = Product.objects.get(slug="orbit-flask")

        response = self.client.post(reverse("demo:checkout"), self.checkout_payload())

        order = Order.objects.get()
        self.assertRedirects(response, order.get_absolute_url())
        self.assertEqual(order.total_amount, product.price)
        self.assertEqual(order.items.get().product_name, product.name)
        product.refresh_from_db()
        self.assertEqual(product.stock, 11)
        self.assertEqual(self.client.session[CART_SESSION_KEY], {})
        self.assertIn(str(order.id), self.client.session["pulse_market_orders"])

    def test_order_detail_is_scoped_to_the_customer_session(self):
        self.add_product()
        self.client.post(reverse("demo:checkout"), self.checkout_payload())
        order = Order.objects.get()

        visible = self.client.get(order.get_absolute_url())
        self.assertEqual(visible.status_code, 200)
        self.assertContains(visible, order.number)

        self.client.cookies.clear()
        hidden = self.client.get(order.get_absolute_url())
        self.assertEqual(hidden.status_code, 404)

    def test_empty_checkout_redirects_to_catalog(self):
        response = self.client.get(reverse("demo:checkout"))

        self.assertRedirects(response, reverse("demo:catalog"))

    def test_health_check_verifies_database_access(self):
        response = self.client.get(reverse("demo:health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "available"})


@override_settings(DEMO_OPERATOR_KEY="test-operator-key", DEMO_PAYMENT_DELAY_SECONDS=0)
class DemoScenarioTests(TestCase):
    def setUp(self):
        reset_demo_data()

    def add_product(self, slug="orbit-flask"):
        self.client.post(reverse("demo:cart-add", kwargs={"product_slug": slug}))

    def checkout_payload(self):
        return {
            "email": "demo-user@example.test",
            "delivery_name": "Anmol Demo",
            "idempotency_key": str(uuid.uuid4()),
        }

    def toggle(self, scenario_id, key="test-operator-key"):
        return self.client.post(
            reverse("demo:scenario-toggle", kwargs={"scenario_id": scenario_id}),
            {"operator_key": key},
        )

    def test_operator_key_is_required_to_arm_a_scenario(self):
        response = self.toggle("DJ-001", key="wrong")

        self.assertRedirects(response, reverse("demo:scenario-console"))
        self.assertFalse(ScenarioState.objects.get(pk="DJ-001").is_armed)

    def test_operator_can_arm_and_disarm_a_scenario(self):
        self.toggle("DJ-001")
        self.assertTrue(ScenarioState.objects.get(pk="DJ-001").is_armed)

        self.toggle("DJ-001")
        self.assertFalse(ScenarioState.objects.get(pk="DJ-001").is_armed)

    def test_checkout_edge_case_is_deterministic_and_counted(self):
        self.toggle("DJ-001")
        self.add_product()

        with self.assertRaises(TypeError):
            self.client.post(reverse("demo:checkout"), self.checkout_payload())

        scenario = ScenarioState.objects.get(pk="DJ-001")
        self.assertEqual(scenario.trigger_count, 1)
        self.assertEqual(Order.objects.count(), 0)

    @override_settings(DEBUG=False)
    def test_checkout_edge_case_has_a_user_facing_error_page(self):
        self.toggle("DJ-001")
        self.add_product()
        self.client.raise_request_exception = False

        response = self.client.post(reverse("demo:checkout"), self.checkout_payload())

        self.assertEqual(response.status_code, 500)
        self.assertContains(response, "broke loudly", status_code=500)

    def test_payment_timeout_is_deterministic_and_counted(self):
        self.toggle("DJ-003")
        self.add_product("relay-notebook")

        with self.assertRaises(DemoPaymentTimeout):
            self.client.post(reverse("demo:checkout"), self.checkout_payload())

        scenario = ScenarioState.objects.get(pk="DJ-003")
        self.assertEqual(scenario.trigger_count, 1)
        self.assertEqual(Order.objects.count(), 0)

    def test_n_plus_one_scenario_is_triggered_by_catalog(self):
        self.toggle("DJ-002")

        response = self.client.get(reverse("demo:catalog"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Orbit Flask")
        self.assertEqual(ScenarioState.objects.get(pk="DJ-002").trigger_count, 1)

    def test_duplicate_order_scenario_reuses_an_idempotency_key(self):
        self.toggle("DJ-004")
        self.add_product("relay-notebook")
        first_response = self.client.post(
            reverse("demo:checkout"), self.checkout_payload()
        )
        self.assertEqual(first_response.status_code, 302)

        self.add_product("relay-notebook")
        with self.assertRaises(IntegrityError):
            self.client.post(reverse("demo:checkout"), self.checkout_payload())

        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(ScenarioState.objects.get(pk="DJ-004").trigger_count, 2)

    def test_reset_restores_products_orders_and_scenario_state(self):
        self.add_product()
        self.client.post(reverse("demo:checkout"), self.checkout_payload())
        self.toggle("DJ-002")
        Product.objects.filter(slug="orbit-flask").update(stock=1)

        response = self.client.post(
            reverse("demo:demo-reset"),
            {"operator_key": "test-operator-key"},
        )

        self.assertRedirects(response, reverse("demo:scenario-console"))
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(Product.objects.get(slug="orbit-flask").stock, 12)
        self.assertFalse(ScenarioState.objects.filter(is_armed=True).exists())
        self.assertEqual(self.client.session[CART_SESSION_KEY], {})
