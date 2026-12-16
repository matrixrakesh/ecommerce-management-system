import django_filters

from apps.catalog.models import Category, Product


class ProductFilter(django_filters.FilterSet):
    """Filter active/admin products by category tree slug, brand, and price range."""

    category = django_filters.CharFilter(method="filter_category")
    brand = django_filters.CharFilter(field_name="brand", lookup_expr="iexact")
    min_price = django_filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price", lookup_expr="lte")

    class Meta:
        model = Product
        fields = ("category", "brand", "min_price", "max_price", "is_active")

    def filter_category(self, queryset, name, value):
        cat = Category.objects.filter(slug__iexact=value.strip()).first()
        if cat is None:
            return queryset.none()
        ids = cat.get_descendant_ids(active_only=False)
        return queryset.filter(category_id__in=ids)
