import re
from io import BytesIO

from django.conf import settings
from django.contrib.staticfiles import finders
from django.template.loader import get_template
from django.test import TestCase
from django.urls import reverse
from openpyxl import Workbook

from accounts.models import User
from cart.services import add_item
from products.models import Category, Product

from .excel import import_products


class DashboardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(
            "admin", "admin@example.com", "StrongPass123!"
        )
        self.client.force_login(self.user)
        self.category = Category.objects.create(name="Fashion", slug="fashion")
        self.subcategory = Category.objects.create(
            name="Shirts", slug="shirts", parent=self.category
        )

    def workbook(self, headers, rows):
        workbook = Workbook()
        workbook.active.title = "Fashion"
        workbook.active.append(headers)
        for row in rows:
            workbook.active.append(row)
        upload = BytesIO()
        workbook.save(upload)
        workbook.close()
        upload.seek(0)
        return upload

    def test_failed_import_row_rolls_back_and_next_row_succeeds(self):
        upload = self.workbook(
            [
                "productId",
                "name",
                "subcategory",
                "price",
                "variant1Size",
                "variant1Color",
                "variant1Stock",
            ],
            [
                ["FASH001", "Invalid", "Shirts", 100, "M", "Black", -1],
                ["FASH002", "Valid", "Shirts", 100, "M", "Black", 5],
            ],
        )
        result = import_products(upload, "fashion")
        self.assertEqual(result["failed"], 1)
        self.assertEqual(result["created"], 1)
        self.assertFalse(Product.objects.filter(product_id="FASH001").exists())
        self.assertTrue(Product.objects.filter(product_id="FASH002").exists())

    def test_reimport_preserves_cart_variant(self):
        upload = self.workbook(
            [
                "productId",
                "name",
                "subcategory",
                "price",
                "variant1Size",
                "variant1Color",
                "variant1Stock",
            ],
            [["FASH001", "Shirt", "Shirts", 100, "M", "Black", 5]],
        )
        import_products(upload, "fashion")
        product = Product.objects.get(product_id="FASH001")
        variant = product.variants.get()
        item = add_item(self.user, product.pk, variant_id=variant.pk)
        upload.seek(0)
        result = import_products(upload, "fashion")
        self.assertEqual(result["updated"], 1)
        item.refresh_from_db()
        self.assertEqual(item.variant_id, variant.pk)

    def test_empty_workbook_returns_validation_error(self):
        upload = self.workbook([], [])
        with self.assertRaises(ValueError):
            import_products(upload, "fashion")

    def test_invalid_fashion_variants_return_400(self):
        base = {
            "name": "Shirt",
            "subcategory": "Shirts",
            "price": "100",
            "size_1": "M",
            "colour_1": "Black",
            "stock_1": "5",
            "active": "on",
        }
        for extra in (
            {"stock_1": "bad"},
            {"stock_1": "-1"},
            {"size_2": "M", "colour_2": "Black", "stock_2": "1"},
        ):
            with self.subTest(extra=extra):
                response = self.client.post(
                    reverse("dashboard:product_create", args=["fashion"]),
                    {**base, **extra},
                    HTTP_X_REQUESTED_WITH="XMLHttpRequest",
                )
                self.assertEqual(response.status_code, 400)
        self.assertEqual(Product.objects.count(), 0)

    def test_valid_fashion_product_is_created(self):
        response = self.client.post(
            reverse("dashboard:product_create", args=["fashion"]),
            {
                "name": "Shirt",
                "subcategory": "Shirts",
                "price": "100",
                "size_1": "M",
                "colour_1": "Black",
                "stock_1": "5",
                "active": "on",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Product.objects.get().total_stock, 5)

    def test_pages_and_templates_render_and_static_assets_exist(self):
        for slug in ("grocery", "food"):
            Category.objects.create(name=slug.title(), slug=slug)
        product = Product.objects.create(
            product_id="FASH001",
            name="Shirt",
            category=self.category,
            subcategory=self.subcategory,
            price=100,
            stock=2,
        )
        paths = [
            "/",
            "/fashion/",
            "/grocery/",
            "/food/",
            "/search/",
            "/wishlist/",
            product.get_absolute_url(),
            "/accounts/login/",
            "/accounts/signup/",
            "/accounts/profile/",
            "/cart/",
            "/orders/checkout/",
            "/orders/",
            "/dashboard/",
            "/dashboard/orders/",
        ]
        for slug in ("fashion", "grocery", "food"):
            paths.extend(
                [
                    reverse("dashboard:product_create", args=[slug]),
                    reverse("dashboard:bulk_data", args=[slug]),
                ]
            )
        paths.append(reverse("dashboard:product_edit", args=[product.pk]))
        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                for asset in re.findall(
                    r'(?:href|src)="/static/([^"?]+)', response.content.decode()
                ):
                    self.assertIsNotNone(finders.find(asset), asset)
        for path in (settings.BASE_DIR / "templates").rglob("*.html"):
            get_template(str(path.relative_to(settings.BASE_DIR / "templates")))
