from django.urls import path

from . import views

app_name = "dashboard"
urlpatterns = [
    path("", views.home, name="home"),
    path("<slug:category>/add/", views.product_create, name="product_create"),
    path("product/<int:pk>/edit/", views.product_edit, name="product_edit"),
    path("product/<int:pk>/deactivate/", views.deactivate, name="deactivate"),
    path("<slug:category>/data/", views.bulk_data, name="bulk_data"),
    path("api/import/<slug:category>/", views.import_api, name="import_api"),
    path("template/", views.template_download, name="template"),
    path("orders/", views.orders, name="orders"),
    path("orders/<str:order_number>/status/", views.update_order, name="update_order"),
]
