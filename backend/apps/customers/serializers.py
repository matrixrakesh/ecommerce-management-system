from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.customers.models import Address, CustomerProfile

User = get_user_model()


class CustomerProfileSerializer(serializers.ModelSerializer):
    """Customer profile serializer for self-service read/update."""

    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = CustomerProfile
        fields = ("id", "email", "full_name", "phone", "created_at", "updated_at")
        read_only_fields = ("id", "email", "created_at", "updated_at")

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        if "full_name" in validated_data and instance.user.full_name != instance.full_name:
            instance.user.full_name = instance.full_name
            instance.user.save(update_fields=["full_name"])
        return instance


class AddressSerializer(serializers.ModelSerializer):
    """Customer delivery address serializer."""

    class Meta:
        model = Address
        fields = (
            "id",
            "label",
            "recipient_name",
            "line1",
            "line2",
            "city",
            "state",
            "postal_code",
            "country",
            "is_default",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")


class AdminCustomerSerializer(serializers.ModelSerializer):
    """Read-only staff view of customer accounts and profile summary."""

    phone = serializers.CharField(source="profile.phone", read_only=True, default="")
    address_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = ("id", "email", "full_name", "phone", "is_active", "date_joined", "address_count")
        read_only_fields = fields
