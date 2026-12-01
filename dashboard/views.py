from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from orders.forms import OrderStatusForm
from orders.models import Order, OrderStatusHistory
from products.forms import ProductForm
from products.models import Category, Product, ProductVariant

from .decorators import marketverse_admin_required
from .excel import import_products
from .forms import WorkbookForm, validate_variants


@marketverse_admin_required
def home(request):
    products = Product.objects.select_related(
        "category", "subcategory"
    ).prefetch_related("variants")
    counts = {
        slug: products.filter(category__slug=slug).count()
        for slug in ("fashion", "grocery", "food")
    }
    return render(
        request,
        "dashboard/dashboard.html",
        {"products": products, "counts": counts, "total_count": products.count()},
    )


def _next_id(slug):
    prefix = {"fashion": "FASH", "grocery": "GROC", "food": "FOOD"}[slug]
    number = Product.objects.filter(category__slug=slug).count() + 1
    while Product.objects.filter(product_id=f"{prefix}{number:03d}").exists():
        number += 1
    return f"{prefix}{number:03d}"


@marketverse_admin_required
def product_create(request, category):
    if category not in {"fashion", "grocery", "food"}:
        raise Http404("Unknown product category.")
    parent = get_object_or_404(Category, slug=category, parent__isnull=True)
    form = None
    if request.method == "POST":
        data = request.POST.copy()
        data["discount_percent"] = data.get("discount", 0)
        data["original_price"] = data.get("original_price", "")
        data["low_stock_threshold"] = data.get("low_stock_threshold", 5)
        data["unit"] = data.get("unit", "")
        data["quantity_label"] = data.get("quantity_label", "")
        data["is_featured"] = "on" if "featured" in data else ""
        data["is_active"] = "on" if "active" in data else ""
        data["is_organic"] = "on" if "organic" in data else ""
        data["availability_status"] = data.get("availability", "")
        variants = []
        variant_error = None
        if category == "fashion":
            try:
                variants = validate_variants(request.POST)
            except ValidationError as exc:
                variant_error = exc
            data["stock"] = sum(variant["stock"] for variant in variants)
        subcategory = parent.children.filter(
            name__iexact=data.get("subcategory", "")
        ).first()
        if subcategory:
            data["subcategory"] = subcategory.pk
        files = request.FILES.copy()
        if request.FILES.get("product_image"):
            files["image"] = request.FILES["product_image"]
        form = ProductForm(data, files, category=parent)
        form.is_valid()
        if variant_error:
            form.add_error(None, variant_error)
        if not form.errors:
            with transaction.atomic():
                product = form.save(commit=False)
                product.category = parent
                product.product_id = _next_id(category)
                product.save()
                if category == "fashion":
                    for index, variant in enumerate(variants, 1):
                        ProductVariant.objects.create(
                            product=product,
                            **variant,
                            sku=f"{product.product_id}-V{index}",
                        )
            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse(
                    {
                        "success": True,
                        "productId": product.product_id,
                        "message": "Product added successfully.",
                    },
                    status=201,
                )
            messages.success(request, "Product added successfully.")
            return redirect("dashboard:home")
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse(
                {
                    "success": False,
                    "error": " ".join(
                        e for errors in form.errors.values() for e in errors
                    ),
                },
                status=400,
            )
    template = {
        "fashion": "dash_fashion.html",
        "grocery": "dash_grocery.html",
        "food": "dash_food.html",
    }[category]
    return render(request, f"dashboard/{template}", {"form": form})


@marketverse_admin_required
def product_edit(request, pk):
    product = get_object_or_404(Product.objects.select_related("category"), pk=pk)
    form = ProductForm(
        request.POST or None,
        request.FILES or None,
        instance=product,
        category=product.category,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Product updated successfully.")
        return redirect("dashboard:home")
    return render(
        request, "dashboard/product_edit.html", {"form": form, "product": product}
    )


@marketverse_admin_required
def deactivate(request, pk):
    if request.method == "POST":
        product = get_object_or_404(Product, pk=pk)
        product.is_active = False
        product.save(update_fields=("is_active", "updated_at"))
        messages.success(request, "Product deactivated.")
    return redirect("dashboard:home")


@marketverse_admin_required
def bulk_data(request, category):
    if category not in {"fashion", "grocery", "food"}:
        raise Http404("Unknown product category.")
    return render(
        request,
        "dashboard/bulk_data.html",
        {"category": category, "category_name": category.title()},
    )


@marketverse_admin_required
def import_api(request, category):
    form = WorkbookForm(request.POST, request.FILES)
    if not form.is_valid():
        return JsonResponse(
            {"success": False, "error": " ".join(form.errors["workbook"])}, status=400
        )
    try:
        return JsonResponse(import_products(form.cleaned_data["workbook"], category))
    except (ValueError, KeyError) as exc:
        return JsonResponse({"success": False, "error": str(exc)}, status=400)


@marketverse_admin_required
def template_download(request):
    return FileResponse(
        open(settings.BASE_DIR / "data/MarketVerse_Bulk_Upload_Template.xlsx", "rb"),
        as_attachment=True,
    )


@marketverse_admin_required
def orders(request):
    return render(
        request,
        "dashboard/orders.html",
        {"orders": Order.objects.select_related("user")},
    )


@marketverse_admin_required
def update_order(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    form = OrderStatusForm(request.POST, instance=order)
    if request.method == "POST" and form.is_valid():
        order = form.save()
        OrderStatusHistory.objects.create(
            order=order,
            status=order.status,
            updated_by=request.user,
            note=form.cleaned_data.get("note", ""),
        )
        messages.success(request, "Order status updated.")
    return redirect("dashboard:orders")
