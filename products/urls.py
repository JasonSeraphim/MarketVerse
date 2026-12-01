from django.urls import path

from . import views

app_name = "products"
urlpatterns = [
    path("", views.homepage, name="homepage"),
    path("fashion/", views.category_page, {"category": "fashion"}, name="fashion"),
    path("grocery/", views.category_page, {"category": "grocery"}, name="grocery"),
    path("food/", views.category_page, {"category": "food"}, name="food"),
    path("product/<slug:slug>/", views.product_detail, name="detail"),
    path("api/products/<slug:category>/", views.products_api, name="products_api"),
    path("api/search/", views.search, {"as_json": True}, name="search_api"),
    path("search/", views.search, name="search"),
    path("wishlist/", views.wishlist, name="wishlist"),
    path(
        "wishlist/<int:product_id>/toggle/",
        views.toggle_wishlist,
        name="toggle_wishlist",
    ),
]
