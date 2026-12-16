from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.customers.models import CustomerProfile

User = get_user_model()


class UserMeSerializer(serializers.ModelSerializer):
    """Read-only representation of the currently authenticated user."""

    class Meta:
        model = User
        fields = ("id", "email", "full_name", "is_staff", "is_superuser", "date_joined")
        read_only_fields = fields


class RegisterSerializer(serializers.Serializer):
    """Validate and create a new customer account and profile."""

    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(write_only=True, min_length=8)
    full_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return normalized

    def validate_password(self, value):
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        phone = validated_data.pop("phone", "")
        full_name = validated_data.get("full_name", "")
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=full_name,
        )
        CustomerProfile.objects.create(user=user, full_name=full_name, phone=phone)
        return user


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Simple JWT serializer returning access/refresh plus serialized user summary."""

    def validate(self, attrs):
        if "email" in attrs and isinstance(attrs["email"], str):
            attrs["email"] = attrs["email"].strip().lower()
        data = super().validate(attrs)
        data["user"] = UserMeSerializer(self.user).data
        return data


class TokenResponseSerializer(serializers.Serializer):
    """OpenAPI schema helper for token obtain response."""

    access = serializers.CharField()
    user = UserMeSerializer()


class AccessTokenResponseSerializer(serializers.Serializer):
    """OpenAPI schema helper for token refresh response."""

    access = serializers.CharField()
