from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.catalog.models import Product
from apps.inventory.models import InventoryRecord


@receiver(post_save, sender=Product)
def ensure_inventory_record_exists(sender, instance, created, **kwargs):
    """Initialize an InventoryRecord with zero stock whenever a new Product is created."""
    if created:
        InventoryRecord.objects.get_or_create(product=instance, defaults={"quantity_on_hand": 0})
