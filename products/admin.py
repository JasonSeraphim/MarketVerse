from django.contrib import admin

from .models import Category, Product, ProductImage, ProductVariant, Wishlist


class VariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0


class ImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "parent")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "product_id",
        "name",
        "category",
        "subcategory",
        "price",
        "stock",
        "is_active",
        "is_featured",
    )
    list_filter = ("category", "subcategory", "is_active", "is_featured")
    search_fields = ("product_id", "name", "description", "tags")
    readonly_fields = ("rating", "num_reviews", "units_sold")
    inlines = (VariantInline, ImageInline)


admin.site.register(Wishlist)
