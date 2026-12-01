from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from products.models import Product

from .forms import ReviewForm
from .models import Review


@login_required
@require_POST
def add(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    review = Review.objects.filter(product=product, user=request.user).first()
    form = ReviewForm(request.POST, instance=review)
    if form.is_valid():
        obj = form.save(commit=False)
        obj.product = product
        obj.user = request.user
        obj.save()
        product.refresh_rating()
    return redirect(product)
