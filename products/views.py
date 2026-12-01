from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie

from .models import Category, Product, Wishlist
from .serializers import product_dict

PLACEHOLDER_IMAGE = "https://placehold.co/800x900/f2f3f4/6b7280?text=MarketVerse"


def _products(category=None):
    qs = (
        Product.objects.filter(is_active=True)
        .select_related("category", "subcategory")
        .prefetch_related("variants", "images")
    )
    return qs.filter(category__slug=category) if category else qs


@ensure_csrf_cookie
def homepage(request):
    products = list(_products().filter(is_featured=True)[:6]) or list(_products()[:6])
    return render(
        request,
        "products/homepage.html",
        {"featured_products": products, "placeholder_image": PLACEHOLDER_IMAGE},
    )


@ensure_csrf_cookie
def category_page(request, category):
    get_object_or_404(Category, slug=category, parent__isnull=True)
    qs = _products(category)
    subcategory = request.GET.get("subcategory")
    if subcategory:
        qs = qs.filter(subcategory__slug=subcategory)
    sort = request.GET.get("sort")
    orders = {
        "price_asc": "price",
        "price_desc": "-price",
        "rating": "-rating",
        "newest": "-created_at",
        "popular": "-units_sold",
    }
    qs = qs.order_by(orders.get(sort, "-created_at"))
    return render(
        request,
        f"products/{category}.html",
        {"products": qs, "placeholder_image": PLACEHOLDER_IMAGE},
    )


@ensure_csrf_cookie
def product_detail(request, slug):
    product = get_object_or_404(_products(), slug=slug)
    related = _products(product.category.slug).exclude(pk=product.pk)[:4]
    return render(
        request, "products/detail.html", {"product": product, "related": related}
    )


def products_api(request, category):
    if category not in {"fashion", "grocery", "food"}:
        return JsonResponse(
            {"success": False, "error": "Unknown product category."}, status=404
        )
    return JsonResponse([product_dict(p) for p in _products(category)], safe=False)


def search(request, as_json=False):
    query = request.GET.get("q", "").strip()
    qs = _products()
    if query:
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(tags__icontains=query)
            | Q(category__name__icontains=query)
            | Q(subcategory__name__icontains=query)
        ).distinct()
    data = [product_dict(p) for p in qs[:30]]
    if (
        as_json
        or "application/json" in request.headers.get("Accept", "")
        or request.GET.get("format") == "json"
    ):
        return JsonResponse(data, safe=False)
    return render(request, "products/search.html", {"products": qs, "query": query})


@login_required
def wishlist(request):
    return render(
        request,
        "products/wishlist.html",
        {"items": request.user.wishlist_items.select_related("product")},
    )


@login_required
def toggle_wishlist(request, product_id):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.delete()
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"success": True, "wishlisted": created})
    return redirect(product)
