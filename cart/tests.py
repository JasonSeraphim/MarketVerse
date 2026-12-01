import json

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from products.models import Category, Product, ProductVariant

from .services import add_item


class CartRequestTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("buyer", password="StrongPass123!")
        self.client.force_login(self.user)
        category = Category.objects.create(name="Fashion", slug="fashion")
        subcategory = Category.objects.create(
            name="Shirts", slug="shirts", parent=category
        )
        self.product = Product.objects.create(
            product_id="FASH001",
            name="Shirt",
            category=category,
            subcategory=subcategory,
            price=100,
            stock=5,
        )

    def test_invalid_cart_requests_return_400(self):
        for data in ([], None, "text", {"product_id": 99999}, {"product_id": "bad"}):
            with self.subTest(data=data):
                response = self.client.post(
                    reverse("cart:add"),
                    json.dumps(data),
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.json()["success"])

    def test_missing_variant_returns_400(self):
        ProductVariant.objects.create(
            product=self.product, size="M", color="Black", stock=5, sku="SHIRT-M"
        )
        response = self.client.post(
            reverse("cart:add"), {"product_id": self.product.pk, "variant_id": 99999}
        )
        self.assertEqual(response.status_code, 400)

    def test_inactive_product_cannot_be_updated(self):
        item = add_item(self.user, self.product.pk)
        self.product.is_active = False
        self.product.save()
        response = self.client.post(
            reverse("cart:update", args=[item.pk]), {"quantity": 2}
        )
        self.assertEqual(response.status_code, 400)
        item.refresh_from_db()
        self.assertEqual(item.quantity, 1)
