from django.contrib.auth import get_user_model
from django.db.models import Count
from drf_spectacular.utils import extend_schema
from rest_framework import generics, viewsets
from rest_framework.permissions import IsAuthenticated

from apps.accounts.permissions import IsStaffUser
from apps.customers.models import Address, CustomerProfile
from apps.customers.serializers import (
    AddressSerializer,
    AdminCustomerSerializer,
    CustomerProfileSerializer,
)

User = get_user_model()


class MyProfileView(generics.RetrieveUpdateAPIView):
    """Retrieve or update the authenticated customer's profile."""

    serializer_class = CustomerProfileSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        profile, _ = CustomerProfile.objects.select_related("user").get_or_create(
            user=self.request.user,
            defaults={"full_name": self.request.user.full_name},
        )
        return profile


class MyAddressViewSet(viewsets.ModelViewSet):
    """CRUD for the authenticated customer's delivery addresses."""

    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Address.objects.none()
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


@extend_schema(tags=["Admin Customers"])
class AdminCustomerViewSet(viewsets.ReadOnlyModelViewSet):
    """Staff-only read-only view of customer accounts."""

    serializer_class = AdminCustomerSerializer
    permission_classes = [IsStaffUser]
    search_fields = ["email", "full_name", "profile__phone"]
    ordering_fields = ["date_joined", "email"]

    def get_queryset(self):
        return (
            User.objects.filter(is_staff=False)
            .select_related("profile")
            .annotate(address_count=Count("addresses"))
            .order_by("-date_joined")
        )
