from django.urls import path

from . import views

app_name = "orders"
urlpatterns = [
    path("", views.history, name="history"),
    path("checkout/", views.checkout, name="checkout"),
    path("<str:order_number>/", views.detail, name="detail"),
    path("<str:order_number>/status/", views.status_api, name="status_api"),
]
