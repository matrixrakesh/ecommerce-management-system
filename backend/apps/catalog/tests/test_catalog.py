from decimal import Decimal
from io import BytesIO

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.urls import reverse
from PIL import Image
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product

User = get_user_model()


def _make_png_upload(name="test.png"):
    buf = BytesIO()
    Image.new("RGB", (20, 20), color="blue").save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type="image/png")


@pytest.mark.django_db
def test_product_model_constraints_enforced():
    cat = Category.objects.create(name="Peripherals", slug="peripherals")
    Product.objects.create(category=cat, sku="KB-001", name="Mechanical Keyboard", price=Decimal("89.99"))

    # Unique SKU
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Product.objects.create(
                category=cat, sku="KB-001", name="Duplicate SKU", slug="dup-sku", price=Decimal("10.00")
            )

    # CheckConstraint price >= 0 enforced by MySQL 8.0
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Product.objects.create(
                category=cat, sku="KB-NEG", name="Negative Price", slug="neg-price", price=Decimal("-1.00")
            )


@pytest.mark.django_db
def test_public_catalog_shows_only_active_products_in_active_categories():
    active_cat = Category.objects.create(name="Keyboards", slug="keyboards", is_active=True)
    inactive_cat = Category.objects.create(name="Hidden", slug="hidden", is_active=False)

    p_visible = Product.objects.create(
        category=active_cat, sku="KB-100", name="Pro Keyboard", price=Decimal("120.00"), is_active=True
    )
    p_inactive = Product.objects.create(
        category=active_cat, sku="KB-101", name="Draft Keyboard", price=Decimal("90.00"), is_active=False
    )
    p_hidden_cat = Product.objects.create(
        category=inactive_cat, sku="HD-001", name="Hidden Item", price=Decimal("50.00"), is_active=True
    )

    client = APIClient()
    cat_res = client.get(reverse("public-category-list"))
    assert cat_res.status_code == 200
    assert [c["slug"] for c in cat_res.json()] == ["keyboards"]

    prod_res = client.get(reverse("public-product-list"))
    assert prod_res.status_code == 200
    assert prod_res.json()["count"] == 1
    assert prod_res.json()["results"][0]["sku"] == p_visible.sku

    assert client.get(reverse("public-product-detail", kwargs={"pk": p_inactive.pk})).status_code == 404
    assert client.get(reverse("public-product-detail", kwargs={"pk": p_hidden_cat.pk})).status_code == 404


@pytest.mark.django_db
def test_public_product_search_filter_and_ordering():
    cat_a = Category.objects.create(name="Audio", slug="audio")
    cat_b = Category.objects.create(name="Mice", slug="mice")

    Product.objects.create(category=cat_a, sku="AU-1", name="Studio Mic", price=Decimal("150.00"))
    Product.objects.create(category=cat_b, sku="MS-1", name="Gaming Mouse", price=Decimal("45.00"))
    Product.objects.create(category=cat_b, sku="MS-2", name="Travel Mouse", price=Decimal("25.00"))

    client = APIClient()
    res = client.get(reverse("public-product-list"), {"category": "mice", "ordering": "price"})
    assert res.status_code == 200
    skus = [item["sku"] for item in res.json()["results"]]
    assert skus == ["MS-2", "MS-1"]

    search_res = client.get(reverse("public-product-list"), {"search": "Studio"})
    assert search_res.status_code == 200
    assert search_res.json()["count"] == 1
    assert search_res.json()["results"][0]["sku"] == "AU-1"


@pytest.mark.django_db
def test_admin_catalog_permissions_and_image_upload(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    customer = User.objects.create_user(email="cust@example.com", password="StrongPassword123!")
    staff = User.objects.create_user(
        email="staff@example.com", password="StrongPassword123!", is_staff=True
    )
    cat = Category.objects.create(name="Monitors", slug="monitors")

    client = APIClient()
    assert client.post(reverse("admin-product-list"), {}, format="json").status_code == 401

    client.force_authenticate(user=customer)
    assert client.post(reverse("admin-product-list"), {}, format="json").status_code == 403

    client.force_authenticate(user=staff)
    create_res = client.post(
        reverse("admin-product-list"),
        {
            "category": cat.id,
            "sku": "mon-27",
            "name": "27-inch 4K Monitor",
            "price": "349.99",
            "is_active": True,
        },
        format="json",
    )
    assert create_res.status_code == 201
    product_id = create_res.json()["id"]
    assert create_res.json()["sku"] == "MON-27"

    # Reject invalid non-image upload
    bad_file = SimpleUploadedFile("bad.txt", b"not-an-image", content_type="text/plain")
    bad_upload = client.post(
        reverse("admin-product-upload-image", kwargs={"pk": product_id}),
        {"image": bad_file},
        format="multipart",
    )
    assert bad_upload.status_code == 400

    # Accept valid PNG upload
    good_upload = client.post(
        reverse("admin-product-upload-image", kwargs={"pk": product_id}),
        {"image": _make_png_upload(), "alt_text": "Front view", "is_primary": True},
        format="multipart",
    )
    assert good_upload.status_code == 201
    assert good_upload.json()["is_primary"] is True


@pytest.mark.django_db
def test_hierarchical_category_menu_and_descendant_filtering():
    women = Category.objects.create(name="Women", slug="women", display_order=1)
    clothing = Category.objects.create(
        parent=women, name="Clothing", slug="women-clothing", display_order=1
    )
    dresses = Category.objects.create(
        parent=clothing, name="Dresses", slug="women-dresses", display_order=1
    )
    men = Category.objects.create(name="Men", slug="men", display_order=2)

    Product.objects.create(
        category=dresses,
        brand="Reiss Studio",
        sku="DRS-1",
        name="Midi Dress",
        price=Decimal("95.00"),
    )
    Product.objects.create(
        category=men,
        brand="Barbour Classic",
        sku="MN-1",
        name="Wax Jacket",
        price=Decimal("140.00"),
    )

    client = APIClient()
    menu_res = client.get(reverse("public-category-menu"))
    assert menu_res.status_code == 200
    menu = menu_res.json()
    assert [d["slug"] for d in menu] == ["women", "men"]
    assert menu[0]["children"][0]["slug"] == "women-clothing"
    assert menu[0]["children"][0]["children"][0]["slug"] == "women-dresses"

    # Filtering by top-level parent slug returns descendant products
    women_prods = client.get(reverse("public-product-list"), {"category": "women"})
    assert women_prods.status_code == 200
    assert women_prods.json()["count"] == 1
    assert women_prods.json()["results"][0]["sku"] == "DRS-1"

    brands_res = client.get(reverse("public-product-brands"))
    assert brands_res.status_code == 200
    assert brands_res.json() == ["Barbour Classic", "Reiss Studio"]


@pytest.mark.django_db
def test_category_prevents_self_and_circular_parenting():
    staff = User.objects.create_user(
        email="catstaff@example.com", password="StrongPassword123!", is_staff=True
    )
    root = Category.objects.create(name="Electronics", slug="electronics")
    child = Category.objects.create(parent=root, name="Computers", slug="computers")
    leaf = Category.objects.create(parent=child, name="Laptops", slug="laptops")

    client = APIClient()
    client.force_authenticate(user=staff)

    # Self-parenting rejected
    self_res = client.patch(
        reverse("admin-category-detail", kwargs={"pk": root.id}),
        {"parent": root.id},
        format="json",
    )
    assert self_res.status_code == 400
    assert "parent" in self_res.json()

    # Indirect circular reference rejected (root -> child -> leaf; root.parent = leaf)
    cycle_res = client.patch(
        reverse("admin-category-detail", kwargs={"pk": root.id}),
        {"parent": leaf.id},
        format="json",
    )
    assert cycle_res.status_code == 400
    assert "parent" in cycle_res.json()

    # Defensive visited-ID set prevents infinite loop in get_descendant_ids
    Category.objects.filter(pk=root.pk).update(parent=leaf)
    root.refresh_from_db()
    descendant_ids = root.get_descendant_ids()
    assert set(descendant_ids) == {root.id, child.id, leaf.id}
