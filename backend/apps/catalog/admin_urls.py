from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.catalog.views import AdminCategoryViewSet, AdminProductViewSet

router = DefaultRouter()
router.register("categories", AdminCategoryViewSet, basename="admin-category")
router.register("products", AdminProductViewSet, basename="admin-product")

urlpatterns = [
    path("", include(router.urls)),
]
