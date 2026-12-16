from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.customers.views import AdminCustomerViewSet

router = DefaultRouter()
router.register("", AdminCustomerViewSet, basename="admin-customer")

urlpatterns = [
    path("", include(router.urls)),
]
