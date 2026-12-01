from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from cart.services import get_cart

from .forms import CheckoutForm
from .models import Order
from .services import checkout as create_order


@login_required
def checkout(request):
    cart = get_cart(request.user)
    form = CheckoutForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            order = create_order(
                request.user,
                form.cleaned_data["address"],
                form.cleaned_data["payment_mode"],
            )
            return redirect("orders:detail", order_number=order.order_number)
        except ValidationError as exc:
            form.add_error(None, exc)
    return render(request, "orders/checkout.html", {"form": form, "cart": cart})


@login_required
def history(request):
    return render(
        request,
        "orders/history.html",
        {"orders": request.user.orders.prefetch_related("items")},
    )


@login_required
def detail(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related("items", "status_history"),
        order_number=order_number,
        user=request.user,
    )
    return render(request, "orders/detail.html", {"order": order})


@login_required
def status_api(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return JsonResponse(
        {
            "order_number": order.order_number,
            "status": order.status,
            "history": [
                {
                    "status": h.status,
                    "timestamp": h.timestamp.isoformat(),
                    "note": h.note,
                }
                for h in order.status_history.all()
            ],
        }
    )
