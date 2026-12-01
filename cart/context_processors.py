def cart_summary(request):
    if not request.user.is_authenticated:
        return {"cart_count": 0}
    try:
        return {"cart_count": sum(i.quantity for i in request.user.cart.items.all())}
    except Exception:
        return {"cart_count": 0}
