from django import forms

from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = (
            "name",
            "subcategory",
            "description",
            "tags",
            "price",
            "original_price",
            "discount_percent",
            "stock",
            "low_stock_threshold",
            "unit",
            "quantity_label",
            "brand",
            "image",
            "image_url",
            "is_featured",
            "is_active",
            "is_organic",
            "availability_status",
            "preparation_time",
            "food_type",
        )

    def __init__(self, *args, category=None, **kwargs):
        super().__init__(*args, **kwargs)
        if category:
            self.fields["subcategory"].queryset = category.children.all()

    def clean(self):
        cleaned = super().clean()
        image = cleaned.get("image")
        if image and image.size > 5 * 1024 * 1024:
            self.add_error("image", "Image size must be 5 MB or less.")
        return cleaned
