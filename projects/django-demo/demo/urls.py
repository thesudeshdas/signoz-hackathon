from django.urls import path

from . import views

app_name = "demo"

urlpatterns = [
    path("", views.catalog, name="catalog"),
    path("cart/add/<slug:product_slug>/", views.cart_add, name="cart-add"),
    path("cart/remove/<slug:product_slug>/", views.cart_remove, name="cart-remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("orders/", views.order_list, name="order-list"),
    path("orders/<uuid:order_id>/", views.order_detail, name="order-detail"),
    path("demo/", views.scenario_console, name="scenario-console"),
    path("demo/reset/", views.demo_reset, name="demo-reset"),
    path(
        "demo/scenarios/<str:scenario_id>/toggle/",
        views.scenario_toggle,
        name="scenario-toggle",
    ),
    path("health/", views.health, name="health"),
]
