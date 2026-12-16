from django.urls import path

from apps.reports.views import (
    InventorySummaryReportView,
    OrdersStatusReportView,
    SalesSummaryReportView,
)

urlpatterns = [
    path("sales/", SalesSummaryReportView.as_view(), name="admin-report-sales"),
    path("orders/", OrdersStatusReportView.as_view(), name="admin-report-orders"),
    path("inventory/", InventorySummaryReportView.as_view(), name="admin-report-inventory"),
]
