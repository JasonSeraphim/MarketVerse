from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from orders.models import Coupon
from products.models import Category, Product, ProductVariant

CATALOG = {
    "Fashion": ["T-Shirts", "Shirts", "Trousers", "Pajamas"],
    "Grocery": [
        "Fruits & Vegetables",
        "Staples",
        "Beverages",
        "Snacks & Packaged Foods",
    ],
    "Food": ["Meals", "Desserts", "Beverages"],
}
PRODUCTS = [
    (
        "FASH001",
        "Classic Cotton T-Shirt",
        "Fashion",
        "T-Shirts",
        "799",
        "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?auto=format&fit=crop&w=800&q=85",
    ),
    (
        "FASH002",
        "Oxford Everyday Shirt",
        "Fashion",
        "Shirts",
        "1299",
        "https://images.unsplash.com/photo-1598808503746-f34c53b9323e?auto=format&fit=crop&w=800&q=85",
    ),
    (
        "GROC001",
        "Organic Vegetable Basket",
        "Grocery",
        "Fruits & Vegetables",
        "349",
        "https://images.unsplash.com/photo-1610348725531-843dff563e2c?auto=format&fit=crop&w=800&q=85",
    ),
    (
        "GROC002",
        "Premium Basmati Rice",
        "Grocery",
        "Staples",
        "499",
        "https://images.unsplash.com/photo-1586201375761-83865001e31c?auto=format&fit=crop&w=800&q=85",
    ),
    (
        "FOOD001",
        "Garden Fresh Bowl",
        "Food",
        "Meals",
        "299",
        "https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=800&q=85",
    ),
    (
        "FOOD002",
        "Chocolate Celebration Cake",
        "Food",
        "Desserts",
        "549",
        "https://images.unsplash.com/photo-1578985545062-69928b1d9587?auto=format&fit=crop&w=800&q=85",
    ),
]


class Command(BaseCommand):
    help = "Idempotently seed MarketVerse categories, products, variants and coupons."

    def handle(self, *args, **options):
        categories = {}
        for parent_name, children in CATALOG.items():
            parent, _ = Category.objects.update_or_create(
                slug=slugify(parent_name), defaults={"name": parent_name}
            )
            categories[(parent_name, None)] = parent
            for child_name in children:
                child, _ = Category.objects.update_or_create(
                    slug=f"{parent.slug}-{slugify(child_name)}",
                    defaults={"name": child_name, "parent": parent},
                )
                categories[(parent_name, child_name)] = child
        for pid, name, parent_name, child_name, price, image_url in PRODUCTS:
            product, _ = Product.objects.update_or_create(
                product_id=pid,
                defaults={
                    "name": name,
                    "category": categories[(parent_name, None)],
                    "subcategory": categories[(parent_name, child_name)],
                    "description": f"A carefully selected {name.lower()} from MarketVerse.",
                    "price": Decimal(price),
                    "stock": 30,
                    "unit": "pc",
                    "image_url": image_url,
                    "is_active": True,
                    "is_featured": pid.endswith("001"),
                },
            )
            if parent_name == "Fashion":
                for size, color, stock in (
                    ("S", "Black", 8),
                    ("M", "Black", 12),
                    ("L", "White", 10),
                ):
                    ProductVariant.objects.update_or_create(
                        product=product,
                        size=size,
                        color=color,
                        defaults={
                            "stock": stock,
                            "sku": f"{pid}-{size}-{color}".upper(),
                        },
                    )
        Coupon.objects.update_or_create(
            code="WELCOME10",
            defaults={
                "discount_percent": 10,
                "min_order_value": 500,
                "expiry_date": timezone.now() + timedelta(days=365),
                "usage_limit": 1000,
                "is_active": True,
            },
        )
        self.stdout.write(self.style.SUCCESS("MarketVerse sample data is ready."))
