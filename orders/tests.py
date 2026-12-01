from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import Address, User
from cart.services import add_item
from products.models import Category, Product

from .services import checkout


class CheckoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("buyer", password="StrongPass123!")
        parent = Category.objects.create(name="Grocery", slug="grocery")
        child = Category.objects.create(
            name="Staples", slug="grocery-staples", parent=parent
        )
        self.product = Product.objects.create(
            product_id="GROC999",
            name="Rice",
            category=parent,
            subcategory=child,
            price="100",
            stock=1,
        )
        self.address = Address.objects.create(
            user=self.user,
            full_name="Test Buyer",
            phone="9999999999",
            address_line_1="1 Main Road",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560001",
        )

    def test_checkout_reduces_stock_and_clears_cart(self):
        add_item(self.user, self.product.pk)
        order = checkout(self.user, self.address)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        self.assertEqual(order.items.count(), 1)
        self.assertFalse(self.user.cart.items.exists())

    def test_cart_rejects_quantity_above_stock(self):
        with self.assertRaises(ValidationError):
            add_item(self.user, self.product.pk, 2)

    def test_inactive_variant_blocks_checkout(self):
        from products.models import ProductVariant

        variant = ProductVariant.objects.create(
            product=self.product, size="M", color="Black", stock=1, sku="RICE-M"
        )
        add_item(self.user, self.product.pk, variant_id=variant.pk)
        variant.is_active = False
        variant.save()
        with self.assertRaises(ValidationError):
            checkout(self.user, self.address)
        self.assertEqual(self.user.orders.count(), 0)
        self.assertTrue(self.user.cart.items.exists())

    def test_coupon_rounding_matches_cart(self):
        from datetime import timedelta
        from decimal import Decimal

        from django.utils import timezone

        from .models import Coupon

        self.product.price = Decimal("100.01")
        self.product.save()
        add_item(self.user, self.product.pk)
        cart = self.user.cart
        cart.coupon = Coupon.objects.create(
            code="SAVE",
            discount_percent=15,
            expiry_date=timezone.now() + timedelta(days=1),
        )
        cart.save()
        expected_total = cart.total
        order = checkout(self.user, self.address)
        self.assertEqual(order.total_amount, expected_total)
        cart.coupon.refresh_from_db()
        self.assertEqual(cart.coupon.times_used, 1)

    def test_expired_coupon_is_not_counted(self):
        from datetime import timedelta

        from django.utils import timezone

        from .models import Coupon

        add_item(self.user, self.product.pk)
        coupon = Coupon.objects.create(
            code="EXPIRED",
            discount_percent=15,
            expiry_date=timezone.now() - timedelta(days=1),
        )
        cart = self.user.cart
        cart.coupon = coupon
        cart.save()
        order = checkout(self.user, self.address)
        coupon.refresh_from_db()
        self.assertEqual(order.discount_amount, 0)
        self.assertEqual(coupon.times_used, 0)

    def test_other_users_address_is_rejected(self):
        other = User.objects.create_user("other")
        self.address.user = other
        self.address.save()
        add_item(self.user, self.product.pk)
        with self.assertRaises(ValidationError):
            checkout(self.user, self.address)
