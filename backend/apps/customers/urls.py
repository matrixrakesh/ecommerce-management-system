from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.customers.views import MyAddressViewSet, MyProfileView

router = DefaultRouter()
router.register("me/addresses", MyAddressViewSet, basename="my-address")

urlpatterns = [
    path("me/", MyProfileView.as_view(), name="my-profile"),
    path("", include(router.urls)),
]
