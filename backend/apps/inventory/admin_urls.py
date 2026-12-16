from django.urls import path

from apps.inventory.views import (
    AdminInventoryAdjustView,
    AdminInventoryDetailView,
    AdminInventoryListView,
    AdminStockMovementListView,
)

urlpatterns = [
    path("", AdminInventoryListView.as_view(), name="admin-inventory-list"),
    path("<int:product_id>/", AdminInventoryDetailView.as_view(), name="admin-inventory-detail"),
    path("<int:product_id>/adjust/", AdminInventoryAdjustView.as_view(), name="admin-inventory-adjust"),
    path(
        "<int:product_id>/movements/",
        AdminStockMovementListView.as_view(),
        name="admin-inventory-movements",
    ),
]
