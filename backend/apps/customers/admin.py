from django.contrib import admin

from apps.customers.models import Address, CustomerProfile


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "full_name", "phone", "updated_at")
    search_fields = ("user__email", "full_name", "phone")


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("user", "label", "recipient_name", "city", "country", "is_default")
    list_filter = ("country", "is_default")
    search_fields = ("user__email", "recipient_name", "line1", "city", "postal_code")
