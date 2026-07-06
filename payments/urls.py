from django.urls import path

from .views import (
    AdminPaymentListView,
    AdminPaymentUpdateView,
    CustomerPaymentDetailView,
    CustomerPaymentListView,
    InitiatePaymentView,
)

urlpatterns = [
    path("initiate/", InitiatePaymentView.as_view(), name="payment-initiate"),
    path("", CustomerPaymentListView.as_view(), name="payment-list"),
    path("<uuid:pk>/", CustomerPaymentDetailView.as_view(), name="payment-detail"),
    # Admin
    path("admin/", AdminPaymentListView.as_view(), name="admin-payment-list"),
    path("admin/<uuid:pk>/", AdminPaymentUpdateView.as_view(), name="admin-payment-update"),
]
