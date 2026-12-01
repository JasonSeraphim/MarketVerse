from django.test import TestCase

from .models import Category, Product


class ProductTests(TestCase):
    def test_discounted_price_is_decimal(self):
        parent = Category.objects.create(name="Food", slug="food")
        child = Category.objects.create(name="Meals", slug="food-meals", parent=parent)
        product = Product.objects.create(
            product_id="FOOD999",
            name="Meal",
            category=parent,
            subcategory=child,
            price="100.00",
            discount_percent="15.00",
        )
        self.assertEqual(str(product.current_price), "85.00")

    def test_search_api_returns_json_without_accept_header(self):
        response = self.client.get("/api/search/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])
