import json

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from orders.models import Coupon

from .models import CartItem
from .services import add_item, get_cart


def _data(request):
    if request.content_type == "application/json":
        try:
            data = json.loads(request.body or "{}")
            return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}
    return request.POST


@login_required
def detail(request):
    return render(request, "cart/detail.html", {"cart": get_cart(request.user)})


@login_required
@require_POST
def add(request):
    data = _data(request)
    try:
        item = add_item(
            request.user,
            data.get("product_id"),
            data.get("quantity", 1),
            data.get("variant_id") or None,
        )
        return JsonResponse(
            {
                "success": True,
                "item_id": item.pk,
                "cart_count": sum(i.quantity for i in item.cart.items.all()),
            }
        )
    except (ObjectDoesNotExist, ValidationError, ValueError, TypeError) as exc:
        message = (
            exc.messages[0]
            if isinstance(exc, ValidationError)
            else "Invalid cart request."
        )
        return JsonResponse({"success": False, "error": message}, status=400)


@login_required
@require_POST
def update(request, item_id):
    item = get_object_or_404(
        CartItem.objects.select_related("product", "variant"),
        pk=item_id,
        cart__user=request.user,
    )
    try:
        quantity = int(_data(request).get("quantity", 1))
    except (ValueError, TypeError):
        return JsonResponse({"error": "Invalid quantity."}, status=400)
    if quantity <= 0:
        item.delete()
        return JsonResponse({"success": True, "removed": True})
    if not item.product.is_active or (item.variant and not item.variant.is_active):
        return JsonResponse(
            {"error": "This product is no longer available."}, status=400
        )
    available = item.variant.stock if item.variant else item.product.stock
    if quantity > available:
        return JsonResponse(
            {"error": f"Only {available} item(s) are available."}, status=400
        )
    item.quantity = quantity
    item.price_at_add = item.product.current_price
    item.save()
    return JsonResponse(
        {"success": True, "subtotal": str(item.subtotal), "total": str(item.cart.total)}
    )


@login_required
@require_POST
def remove(request, item_id):
    get_object_or_404(CartItem, pk=item_id, cart__user=request.user).delete()
    return redirect("cart:detail")


@login_required
@require_POST
def clear(request):
    get_cart(request.user).items.all().delete()
    return redirect("cart:detail")


@login_required
@require_POST
def apply_coupon(request):
    cart = get_cart(request.user)
    coupon = Coupon.objects.filter(
        code__iexact=request.POST.get("code", "").strip()
    ).first()
    if not coupon or not coupon.is_valid_for(cart.subtotal):
        return JsonResponse(
            {"success": False, "error": "Coupon is invalid or not applicable."},
            status=400,
        )
    cart.coupon = coupon
    cart.save(update_fields=("coupon", "updated_at"))
    return JsonResponse(
        {
            "success": True,
            "discount": str(cart.discount_amount),
            "total": str(cart.total),
        }
    )
