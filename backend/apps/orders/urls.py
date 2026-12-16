from django.urls import path

from apps.orders.views import (
    CustomerOrderDetailView,
    CustomerOrderListCreateView,
    PayPalConfigView,
    PayPalOrderCancelView,
    PayPalOrderCaptureView,
    PayPalOrderCreateView,
)

urlpatterns = [
    path("", CustomerOrderListCreateView.as_view(), name="customer-order-list"),
    path("paypal/config/", PayPalConfigView.as_view(), name="paypal-config"),
    path("paypal/create/", PayPalOrderCreateView.as_view(), name="paypal-order-create"),
    path("paypal/capture/", PayPalOrderCaptureView.as_view(), name="paypal-order-capture"),
    path("paypal/cancel/", PayPalOrderCancelView.as_view(), name="paypal-order-cancel"),
    path("<int:pk>/", CustomerOrderDetailView.as_view(), name="customer-order-detail"),
]
