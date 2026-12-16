from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image, ImageDraw

from apps.catalog.models import Category, Product, ProductImage
from apps.customers.models import Address, CustomerProfile
from apps.inventory.models import InventoryRecord, StockMovement
from apps.inventory.services import adjust_stock

User = get_user_model()

LEGACY_TECH_SLUGS = ["keyboards", "mice", "audio", "monitors", "accessories", "cables"]

# BrandAlley UK-inspired 3-level department -> group -> leaf hierarchy
CATEGORY_TREE = [
    {
        "name": "Women",
        "slug": "women",
        "display_order": 1,
        "description": "Women's designer clothing, footwear, accessories, and lingerie.",
        "children": [
            {
                "name": "Clothing",
                "slug": "women-clothing",
                "display_order": 1,
                "children": [
                    {"name": "Dresses & Jumpsuits", "slug": "women-dresses-jumpsuits", "display_order": 1},
                    {"name": "Coats & Jackets", "slug": "women-coats-jackets", "display_order": 2},
                    {"name": "Blazers", "slug": "women-blazers", "display_order": 3},
                    {"name": "Knitwear", "slug": "women-knitwear", "display_order": 4},
                    {"name": "Jeans", "slug": "women-jeans", "display_order": 5},
                ],
            },
            {
                "name": "Footwear",
                "slug": "women-footwear",
                "display_order": 2,
                "children": [
                    {"name": "Boots & Wellies", "slug": "women-boots", "display_order": 1},
                    {"name": "Trainers", "slug": "women-trainers", "display_order": 2},
                    {"name": "Sandals & Shoes", "slug": "women-sandals-shoes", "display_order": 3},
                ],
            },
            {
                "name": "Accessories",
                "slug": "women-accessories",
                "display_order": 3,
                "children": [
                    {"name": "Handbags", "slug": "women-handbags", "display_order": 1},
                    {"name": "Jewellery & Watches", "slug": "women-jewellery-watches", "display_order": 2},
                    {"name": "Sunglasses", "slug": "women-sunglasses", "display_order": 3},
                ],
            },
            {
                "name": "Lingerie & Nightwear",
                "slug": "women-lingerie",
                "display_order": 4,
                "children": [
                    {"name": "Pyjamas & Nightwear", "slug": "women-pyjamas", "display_order": 1},
                    {"name": "Robes & Dressing Gowns", "slug": "women-robes", "display_order": 2},
                ],
            },
        ],
    },
    {
        "name": "Men",
        "slug": "men",
        "display_order": 2,
        "description": "Men's tailoring, outerwear, footwear, and accessories.",
        "children": [
            {
                "name": "Clothing",
                "slug": "men-clothing",
                "display_order": 1,
                "children": [
                    {"name": "Coats & Jackets", "slug": "men-coats-jackets", "display_order": 1},
                    {"name": "Shirts", "slug": "men-shirts", "display_order": 2},
                    {"name": "Blazers & Suits", "slug": "men-blazers-suits", "display_order": 3},
                    {"name": "Knitwear", "slug": "men-knitwear", "display_order": 4},
                    {"name": "Jeans & Trousers", "slug": "men-jeans-trousers", "display_order": 5},
                ],
            },
            {
                "name": "Footwear",
                "slug": "men-footwear",
                "display_order": 2,
                "children": [
                    {"name": "Smart Shoes", "slug": "men-smart-shoes", "display_order": 1},
                    {"name": "Trainers", "slug": "men-trainers", "display_order": 2},
                    {"name": "Boots", "slug": "men-boots", "display_order": 3},
                ],
            },
            {
                "name": "Accessories",
                "slug": "men-accessories",
                "display_order": 3,
                "children": [
                    {"name": "Bags & Travel", "slug": "men-bags-travel", "display_order": 1},
                    {"name": "Wallets & Belts", "slug": "men-wallets-belts", "display_order": 2},
                    {"name": "Watches & Sunglasses", "slug": "men-watches-sunglasses", "display_order": 3},
                ],
            },
        ],
    },
    {
        "name": "Kids",
        "slug": "kids",
        "display_order": 3,
        "description": "Girls, boys, babywear, and wooden & outdoor toys.",
        "children": [
            {
                "name": "Girls & Boys",
                "slug": "kids-clothing",
                "display_order": 1,
                "children": [
                    {"name": "Dresses & Skirts", "slug": "kids-dresses-skirts", "display_order": 1},
                    {"name": "Tops & Sweatshirts", "slug": "kids-tops-sweatshirts", "display_order": 2},
                    {"name": "Coats & Jackets", "slug": "kids-coats-jackets", "display_order": 3},
                ],
            },
            {
                "name": "Baby & Toys",
                "slug": "kids-baby-toys",
                "display_order": 2,
                "children": [
                    {"name": "Babygrows & Sleepsuits", "slug": "kids-babygrows", "display_order": 1},
                    {"name": "Wooden & Outdoor Toys", "slug": "kids-wooden-toys", "display_order": 2},
                ],
            },
        ],
    },
    {
        "name": "Home",
        "slug": "home",
        "display_order": 4,
        "description": "Bed & bath linen, home decor, fragrance, and furniture.",
        "children": [
            {
                "name": "Bed & Bath",
                "slug": "home-bed-bath",
                "display_order": 1,
                "children": [
                    {"name": "Duvet Covers & Sets", "slug": "home-duvet-sets", "display_order": 1},
                    {"name": "Towels & Bathmats", "slug": "home-towels-bathmats", "display_order": 2},
                ],
            },
            {
                "name": "Home Decor & Living",
                "slug": "home-decor",
                "display_order": 2,
                "children": [
                    {"name": "Candles & Home Fragrance", "slug": "home-candles-fragrance", "display_order": 1},
                    {"name": "Art, Prints & Frames", "slug": "home-art-prints", "display_order": 2},
                ],
            },
            {
                "name": "Furniture",
                "slug": "home-furniture",
                "display_order": 3,
                "children": [
                    {"name": "Sofas & Armchairs", "slug": "home-sofas-armchairs", "display_order": 1},
                    {"name": "Dining & Side Tables", "slug": "home-tables", "display_order": 2},
                ],
            },
        ],
    },
    {
        "name": "Beauty",
        "slug": "beauty",
        "display_order": 5,
        "description": "Skincare, haircare, makeup, fragrance, and bath & body.",
        "children": [
            {
                "name": "Skincare & Makeup",
                "slug": "beauty-skincare-makeup",
                "display_order": 1,
                "children": [
                    {"name": "Skincare", "slug": "beauty-skincare", "display_order": 1},
                    {"name": "Makeup", "slug": "beauty-makeup", "display_order": 2},
                ],
            },
            {
                "name": "Fragrance & Haircare",
                "slug": "beauty-fragrance-hair",
                "display_order": 2,
                "children": [
                    {"name": "Fragrance", "slug": "beauty-fragrance", "display_order": 1},
                    {"name": "Haircare", "slug": "beauty-haircare", "display_order": 2},
                    {"name": "Bath & Body", "slug": "beauty-bath-body", "display_order": 3},
                ],
            },
        ],
    },
]

SYNTHETIC_PRODUCTS = [
    # Women (22 products so ?category=women paginates across 2 pages at page_size=20)
    ("women-dresses-jumpsuits", "Reiss Studio", "WM-DRS-001", "Silk Blend Wrap Midi Dress", "115.00", "Tailored navy wrap midi dress with fluid drape and belted waist.", 14, (30, 58, 138)),
    ("women-dresses-jumpsuits", "Whistles London", "WM-DRS-015", "Pleated Floral Tea Dress", "88.00", "Lightweight chiffon midi dress with flutter sleeves.", 11, (49, 46, 129)),
    ("women-dresses-jumpsuits", "Karen Millen", "WM-DRS-016", "Tailored Belted Shirt Dress", "96.00", "Structured cotton-stretch shirt dress for day-to-evening wear.", 9, (67, 56, 202)),
    ("women-coats-jackets", "Hobbs London", "WM-COT-002", "Double-Breasted Wool Blend Coat", "169.00", "Classic camel longline coat with notched lapels.", 7, (146, 64, 14)),
    ("women-coats-jackets", "AllSaints", "WM-COT-017", "Biker Leather Moto Jacket", "219.00", "Supple lambskin biker jacket with asymmetric zip.", 6, (31, 41, 55)),
    ("women-coats-jackets", "Barbour Classic", "WM-COT-018", "Quilted Longline Parka", "139.00", "Diamond-quilted coat with faux-fur trimmed hood.", 10, (20, 83, 45)),
    ("women-blazers", "Reiss Studio", "WM-BLZ-019", "Single-Breasted Linen Blazer", "124.00", "Relaxed tailored blazer in breathable linen blend.", 13, (55, 65, 81)),
    ("women-blazers", "Mint Velvet", "WM-BLZ-020", "Pinstripe Relaxed Blazer", "105.00", "Smart-casual pinstripe blazer with tortoiseshell buttons.", 8, (75, 85, 99)),
    ("women-knitwear", "Jigsaw", "WM-KNT-021", "Pure Cashmere Crew Jumper", "112.00", "Ultra-soft Grade-A cashmere knit in heather oat.", 15, (161, 98, 7)),
    ("women-knitwear", "White Stuff", "WM-KNT-022", "Cable-Knit Merino Cardigan", "64.00", "Cosy fisherman rib cardigan in merino wool blend.", 18, (180, 83, 9)),
    ("women-jeans", "Paige Denim", "WM-JNS-023", "High-Rise Straight Leg Jeans", "92.00", "Vintage-wash stretch denim with ankle-skimming hem.", 20, (30, 64, 175)),
    ("women-jeans", "7 For All Mankind", "WM-JNS-024", "Slim Kick Flare Jeans", "98.00", "Mid-indigo contour-waist flared denim.", 12, (29, 78, 216)),
    ("women-boots", "Dune Atelier", "WM-BOT-004", "Suede Chelsea Ankle Boots", "74.50", "Soft suede ankle boots with elasticated side gussets.", 3, (68, 64, 60)),
    ("women-boots", "Hunter Original", "WM-BOT-025", "Matte Tall Wellington Boots", "84.00", "Handcrafted natural rubber waterproof boots.", 14, (22, 101, 52)),
    ("women-trainers", "Veja Studio", "WM-TRN-026", "Leather Court Low Trainers", "89.00", "Clean white leather sneakers with contrast heel tab.", 16, (71, 85, 105)),
    ("women-sandals-shoes", "LK Bennett", "WM-SND-027", "Block-Heel Suede Courts", "118.00", "Almond-toe court shoes with cushioned leather footbed.", 9, (131, 24, 67)),
    ("women-handbags", "Radley Heritage", "WM-BAG-003", "Pebbled Leather Crossbody Bag", "89.00", "Full-grain leather zip-top crossbody with adjustable strap.", 12, (88, 28, 135)),
    ("women-handbags", "Coach Outlet", "WM-BAG-028", "Structured Leather Tote Bag", "175.00", "Spacious work-ready leather tote with zip pocket.", 7, (107, 33, 168)),
    ("women-jewellery-watches", "Monica Vinader", "WM-JWL-029", "Vermeil Chain Pendant Necklace", "72.00", "18ct gold-vermeil delicate curb-chain pendant.", 15, (202, 138, 4)),
    ("women-sunglasses", "Ray-Ban Classic", "WM-SUN-030", "Tortoiseshell Acetate Sunglasses", "86.00", "UV400 polarised lenses in classic tortoiseshell frame.", 19, (120, 53, 15)),
    ("women-pyjamas", "The White Loft", "WM-PYJ-031", "Piped Cotton Poplin Pyjama Set", "48.00", "Crisp breathable two-piece pyjama set.", 22, (14, 116, 144)),
    ("women-robes", "Boux Avenue", "WM-ROB-032", "Plush Fleece Hooded Dressing Gown", "38.00", "Supersoft belted fleece robe with deep pockets.", 17, (157, 23, 77)),

    # Men (8 products)
    ("men-coats-jackets", "Barbour Classic", "MN-JKT-005", "Quilted Waxed Field Jacket", "145.00", "Weather-resistant olive field jacket with corduroy collar.", 16, (20, 83, 45)),
    ("men-shirts", "Charles Tyrwhitt", "MN-SHR-006", "Egyptian Cotton Oxford Shirt", "42.00", "Tailored-fit crisp cotton oxford shirt.", 28, (29, 78, 216)),
    ("men-blazers-suits", "Hawes & Curtis", "MN-BLZ-033", "Italian Wool Navy Suit Jacket", "189.00", "Half-canvas tailored navy wool blazer.", 8, (15, 23, 42)),
    ("men-knitwear", "Polo Ralph", "MN-KNT-034", "Merino Half-Zip Jumper", "84.00", "Fine-gauge merino wool mock-neck knit.", 14, (30, 58, 138)),
    ("men-jeans-trousers", "Levi's Vintage", "MN-JNS-035", "501 Selvedge Straight Jeans", "76.00", "Classic straight-leg raw selvedge denim.", 21, (30, 64, 175)),
    ("men-smart-shoes", "Loake Shoemakers", "MN-SHU-036", "Goodyear Welted Leather Brogues", "165.00", "Hand-burnished calf leather Derby brogues.", 6, (120, 53, 15)),
    ("men-trainers", "Oliver Sweeney", "MN-TRN-007", "Italian Leather Low-Top Trainers", "95.00", "Minimalist white calf-leather cupsole trainers.", 9, (51, 65, 85)),
    ("men-wallets-belts", "Aspinal London", "MN-WLT-037", "Saffiano Leather Bifold Wallet", "54.00", "RFID-protected slim bifold wallet in gift box.", 25, (68, 64, 60)),

    # Kids (6 products)
    ("kids-coats-jackets", "JoJo Maman", "KD-COT-008", "Fleece-Lined Waterproof Raincoat", "32.00", "Bright hooded kids raincoat with taped seams.", 19, (217, 119, 6)),
    ("kids-dresses-skirts", "Boden Mini", "KD-DRS-038", "Applique Corduroy Pinafore Dress", "28.00", "Soft cotton corduroy dress with side pockets.", 15, (190, 24, 93)),
    ("kids-tops-sweatshirts", "Joules Junior", "KD-TOP-039", "Striped Breton Long-Sleeve Top", "19.50", "Organic cotton jersey top in classic stripe.", 24, (37, 99, 235)),
    ("kids-tops-sweatshirts", "Frugi Organic", "KD-TOP-040", "Brushed Cotton Zip Hoodie", "26.00", "Cosy organic fleece zip-up hoodie.", 16, (5, 150, 105)),
    ("kids-babygrows", "Mori Baby", "KD-BBY-041", "Bamboo Cotton Zip Sleepsuit", "24.00", "Two-way zip bamboo sleepsuit for gentle comfort.", 20, (14, 165, 233)),
    ("kids-wooden-toys", "Le Toy Van", "KD-TOY-009", "FSC Wooden Railway Play Set", "44.00", "45-piece sustainably sourced wooden train track set.", 4, (180, 83, 9)),

    # Home (6 products)
    ("home-duvet-sets", "The White Loft", "HM-DUV-010", "400-Thread-Count Cotton Sateen Duvet Set", "79.00", "Silky combed cotton sateen king duvet set.", 15, (71, 85, 105)),
    ("home-towels-bathmats", "Christy Towels", "HM-TWL-042", "Egyptian Cotton 6-Piece Towel Bale", "46.00", "650gsm plush bath sheets, hand towels, and face cloths.", 18, (15, 118, 110)),
    ("home-candles-fragrance", "Neom Botanics", "HM-CND-011", "Fig & Cedarwood 3-Wick Candle", "36.00", "Hand-poured natural wax candle with 50h burn time.", 22, (120, 53, 15)),
    ("home-art-prints", "Oliver Bonas", "HM-ART-043", "Framed Botanical Giclee Print", "42.00", "Oak-framed archival botanical illustration.", 11, (22, 101, 52)),
    ("home-sofas-armchairs", "Swoon Living", "HM-CHR-012", "Velvet Scalloped Accent Armchair", "289.00", "Plush forest-emerald velvet armchair.", 2, (6, 78, 59)),
    ("home-tables", "Made Atelier", "HM-TBL-044", "Solid Oak Nested Side Tables", "135.00", "Set of two solid European oak round side tables.", 5, (146, 64, 14)),

    # Beauty (6 products)
    ("beauty-skincare", "Elemis Spa", "BT-SKN-013", "Marine Collagen Renewal Cream (50ml)", "58.00", "Lightweight anti-ageing day cream for deep hydration.", 17, (190, 24, 93)),
    ("beauty-skincare", "Liz Earle", "BT-SKN-045", "Botanical Hot Cloth Cleanser Set", "29.00", "Creamy botanical cleanser with pure muslin cloths.", 23, (16, 185, 129)),
    ("beauty-makeup", "Laura Mercier", "BT-MKP-046", "Translucent Loose Setting Powder", "31.00", "Sheer silky powder for 16-hour soft-matte finish.", 19, (219, 39, 119)),
    ("beauty-haircare", "Philip Kingsley", "BT-HAR-047", "Elasticizer Deep-Conditioning Mask", "34.00", "Pre-shampoo moisture mask for bounce and shine.", 14, (124, 58, 237)),
    ("beauty-fragrance", "Molton & Bloom", "BT-FRG-014", "Bergamot & Amber Eau de Parfum (100ml)", "68.00", "Warm citrus and woody amber signature fragrance.", 10, (157, 23, 77)),
    ("beauty-bath-body", "Rituals Home", "BT-BTH-048", "Cherry Blossom Foaming Shower Gel Duo", "22.00", "Rich soothing shower foam enriched with rice milk.", 26, (225, 29, 72)),
]


def _build_placeholder_image(brand: str, sku: str, name: str, color: tuple[int, int, int]) -> ContentFile:
    img = Image.new("RGB", (640, 420), color=color)
    draw = ImageDraw.Draw(img)
    draw.rectangle([(24, 24), (616, 396)], outline=(255, 255, 255), width=3)
    draw.text((48, 155), brand.upper(), fill=(255, 255, 255))
    draw.text((48, 190), name[:38], fill=(241, 245, 249))
    draw.text((48, 225), sku, fill=(203, 213, 225))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return ContentFile(buf.getvalue(), name=f"{sku.lower()}.png")


def _upsert_category_tree(nodes, parent=None, slug_map=None):
    if slug_map is None:
        slug_map = {}
    for node in nodes:
        cat, _ = Category.objects.update_or_create(
            slug=node["slug"],
            defaults={
                "parent": parent,
                "name": node["name"],
                "description": node.get("description", ""),
                "display_order": node.get("display_order", 0),
                "show_in_menu": True,
                "is_active": True,
            },
        )
        slug_map[cat.slug] = cat
        if node.get("children"):
            _upsert_category_tree(node["children"], parent=cat, slug_map=slug_map)
    return slug_map


class Command(BaseCommand):
    help = "Populate BrandAlley-style category hierarchy, synthetic products, images, and demo accounts."

    @transaction.atomic
    def handle(self, *args, **options):
        Category.objects.filter(slug__in=LEGACY_TECH_SLUGS).update(is_active=False, show_in_menu=False)

        cat_map = _upsert_category_tree(CATEGORY_TREE)

        for cat_slug, brand, sku, name, price, desc, stock, color in SYNTHETIC_PRODUCTS:
            prod, created = Product.objects.update_or_create(
                sku=sku,
                defaults={
                    "category": cat_map[cat_slug],
                    "brand": brand,
                    "name": name,
                    "price": Decimal(price),
                    "description": desc,
                    "is_active": True,
                },
            )
            inv = InventoryRecord.objects.filter(product=prod).first()
            if created or (inv and inv.quantity_on_hand == 0 and not inv.movements.exists()):
                adjust_stock(
                    product=prod,
                    quantity_delta=stock,
                    reason=StockMovement.Reason.RESTOCK,
                    reference="DEMO-SEED",
                )
            if not prod.images.exists():
                ProductImage.objects.create(
                    product=prod,
                    image=_build_placeholder_image(brand, sku, name, color),
                    alt_text=name,
                    is_primary=True,
                )

        if not User.objects.filter(email="demo.customer@example.com").exists():
            customer = User.objects.create_user(
                email="demo.customer@example.com",
                password="DemoPassword123!",
                full_name="Demo Customer",
            )
            CustomerProfile.objects.get_or_create(
                user=customer,
                defaults={"full_name": "Demo Customer", "phone": "+1-555-0101"},
            )
            Address.objects.get_or_create(
                user=customer,
                line1="742 Evergreen Terrace",
                defaults={
                    "label": "Home",
                    "recipient_name": "Demo Customer",
                    "city": "Springfield",
                    "state": "OR",
                    "postal_code": "97477",
                    "country": "USA",
                    "is_default": True,
                },
            )

        if not User.objects.filter(email="demo.admin@example.com").exists():
            User.objects.create_superuser(
                email="demo.admin@example.com",
                password="DemoAdminPassword123!",
                full_name="Demo Store Admin",
            )

        active_cats = Category.objects.filter(is_active=True).count()
        active_prods = Product.objects.filter(is_active=True, category__is_active=True).count()
        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {active_cats} active categories and {active_prods} active products."
            )
        )
