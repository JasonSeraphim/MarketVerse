from django.core.exceptions import ValidationError
from django.db import transaction

from products.models import Product, ProductVariant

from .models import Cart, CartItem


def get_cart(user):
    return Cart.objects.get_or_create(user=user)[0]


@transaction.atomic
def add_item(user, product_id, quantity=1, variant_id=None):
    quantity = int(quantity)
    if quantity < 1:
        raise ValidationError("Quantity must be at least one.")
    product = Product.objects.select_for_update().get(pk=product_id, is_active=True)
    variant = None
    available = product.stock
    if product.variants.exists():
        if not variant_id:
            raise ValidationError("Choose a size and colour.")
        variant = ProductVariant.objects.select_for_update().get(
            pk=variant_id, product=product, is_active=True
        )
        available = variant.stock
    cart = get_cart(user)
    item = CartItem.objects.filter(cart=cart, product=product, variant=variant).first()
    final_quantity = quantity + (item.quantity if item else 0)
    if final_quantity > available:
        raise ValidationError(f"Only {available} item(s) are available.")
    if item:
        item.quantity = final_quantity
        item.price_at_add = product.current_price
        item.save()
    else:
        item = CartItem.objects.create(
            cart=cart,
            product=product,
            variant=variant,
            quantity=quantity,
            price_at_add=product.current_price,
        )
    return item
