from django.urls import path

from .views import (
    AdminOrderListView,
    AdminOrderUpdateView,
    CheckoutView,
    CustomerOrderDetailView,
    CustomerOrderListView,
    OrderCancelView,
)

urlpatterns = [
    path("checkout/", CheckoutView.as_view(), name="checkout"),
    path("", CustomerOrderListView.as_view(), name="order-list"),
    path("<uuid:pk>/", CustomerOrderDetailView.as_view(), name="order-detail"),
    path("<uuid:pk>/cancel/", OrderCancelView.as_view(), name="order-cancel"),
    # Admin
    path("admin/", AdminOrderListView.as_view(), name="admin-order-list"),
    path("admin/<uuid:pk>/", AdminOrderUpdateView.as_view(), name="admin-order-update"),
]
