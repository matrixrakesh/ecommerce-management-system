from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.catalog.views import PublicCategoryViewSet, PublicProductViewSet

router = DefaultRouter()
router.register("categories", PublicCategoryViewSet, basename="public-category")
router.register("products", PublicProductViewSet, basename="public-product")

urlpatterns = [
    path("", include(router.urls)),
]
