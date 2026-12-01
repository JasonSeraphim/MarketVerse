from decimal import Decimal
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import transaction

from cart.models import Cart
from products.models import Product, ProductVariant

from .models import Coupon, Order, OrderItem, OrderStatusHistory


@transaction.atomic
def checkout(user, address, payment_mode="Cash on Delivery"):
    if address.user_id != user.pk:
        raise ValidationError("Choose one of your own delivery addresses.")
    cart = Cart.objects.select_for_update().get(user=user)
    coupon = (
        Coupon.objects.select_for_update().get(pk=cart.coupon_id)
        if cart.coupon_id
        else None
    )
    lines = list(cart.items.select_related("product", "variant"))
    if not lines:
        raise ValidationError("Your cart is empty.")
    locked = {
        p.pk: p
        for p in Product.objects.select_for_update().filter(
            pk__in=[line.product_id for line in lines]
        )
    }
    variant_ids = [line.variant_id for line in lines if line.variant_id]
    variants = {
        v.pk: v
        for v in ProductVariant.objects.select_for_update().filter(pk__in=variant_ids)
    }
    subtotal = Decimal("0.00")
    for line in lines:
        product = locked[line.product_id]
        available = (
            variants[line.variant_id].stock if line.variant_id else product.stock
        )
        variant = variants.get(line.variant_id)
        if (
            not product.is_active
            or (variant and (not variant.is_active or variant.product_id != product.pk))
            or line.quantity > available
        ):
            raise ValidationError(f"Insufficient stock for {product.name}.")
        subtotal += product.current_price * line.quantity
    discount = Decimal("0.00")
    coupon_applied = coupon and coupon.is_valid_for(subtotal)
    if coupon_applied:
        discount = (subtotal * coupon.discount_percent / Decimal("100")).quantize(
            Decimal("0.01")
        )
    address_text = f"{address.full_name}\n{address.address_line_1}\n{address.address_line_2}\n{address.city}, {address.state} {address.postal_code}\n{address.country}\nPhone: {address.phone}"
    order = Order.objects.create(
        user=user,
        order_number=f"MV-{uuid4().hex[:10].upper()}",
        subtotal=subtotal,
        discount_amount=discount,
        total_amount=subtotal - discount,
        payment_mode=payment_mode,
        delivery_address=address_text,
    )
    for line in lines:
        product = locked[line.product_id]
        variant = variants.get(line.variant_id)
        price = product.current_price
        OrderItem.objects.create(
            order=order,
            product=product,
            product_name=product.name,
            variant_description=f"{variant.size} / {variant.color}" if variant else "",
            quantity=line.quantity,
            unit_price=price,
            subtotal=price * line.quantity,
        )
        if variant:
            variant.stock -= line.quantity
            variant.save(update_fields=("stock", "updated_at"))
        else:
            product.stock -= line.quantity
        product.units_sold += line.quantity
        product.save(update_fields=("stock", "units_sold", "updated_at"))
    OrderStatusHistory.objects.create(
        order=order, status=order.status, updated_by=user, note="Order placed"
    )
    if coupon_applied:
        coupon.times_used += 1
        coupon.save(update_fields=("times_used", "updated_at"))
    cart.items.all().delete()
    cart.coupon = None
    cart.save(update_fields=("coupon", "updated_at"))
    return order
