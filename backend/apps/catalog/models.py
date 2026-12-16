from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Q
from django.utils.text import slugify

from apps.catalog.validators import validate_product_image


class Category(models.Model):
    """Hierarchical product category supporting department -> group -> leaf menus."""

    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
    )
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    show_in_menu = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        if self.parent_id:
            return f"{self.parent.name} > {self.name}"
        return self.name

    def clean(self):
        if self.pk and self.parent_id == self.pk:
            raise ValidationError({"parent": "A category cannot be its own parent."})
        visited = {self.pk} if self.pk else set()
        cursor = self.parent
        while cursor is not None:
            if cursor.pk in visited:
                raise ValidationError({"parent": "Circular category hierarchy is not allowed."})
            visited.add(cursor.pk)
            cursor = cursor.parent

    def get_descendant_ids(self, active_only: bool = False) -> list[int]:
        """Return this category's ID plus all descendant category IDs safely."""
        ids = [self.id]
        visited = {self.id}
        frontier = [self.id]
        while frontier:
            qs = Category.objects.filter(parent_id__in=frontier)
            if active_only:
                qs = qs.filter(is_active=True)
            next_ids = [
                cid for cid in qs.values_list("id", flat=True) if cid not in visited
            ]
            if not next_ids:
                break
            visited.update(next_ids)
            ids.extend(next_ids)
            frontier = next_ids
        return ids

    def save(self, *args, **kwargs):
        if not self.slug:
            base = f"{self.parent.slug}-{self.name}" if self.parent_id else self.name
            self.slug = slugify(base)
        super().save(*args, **kwargs)


class Product(models.Model):
    """Sellable SKU belonging to a category."""

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )
    brand = models.CharField(max_length=120, blank=True, default="", db_index=True)
    sku = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gte=Decimal("0.00")),
                name="catalog_product_price_gte_0",
            ),
        ]

    def __str__(self):
        return f"{self.sku} - {self.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.name}-{self.sku}")
        super().save(*args, **kwargs)


class ProductImage(models.Model):
    """Product image stored locally/media with extension & Pillow validation."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField(
        upload_to="products/%Y/%m/",
        validators=[validate_product_image],
    )
    alt_text = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "sort_order", "id"]

    def __str__(self):
        return f"Image<{self.product.sku}>"

    @transaction.atomic
    def save(self, *args, **kwargs):
        if self.is_primary:
            ProductImage.objects.filter(product=self.product, is_primary=True).exclude(
                pk=self.pk
            ).update(is_primary=False)
        super().save(*args, **kwargs)
