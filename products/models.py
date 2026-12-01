from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="children"
    )
    icon = models.CharField(max_length=100, blank=True)
    banner_image = models.ImageField(upload_to="categories/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ("name",)

    def __str__(self):
        return self.name


class Product(models.Model):
    product_id = models.CharField(max_length=20, unique=True, db_index=True)
    name = models.CharField(max_length=200, db_index=True)
    slug = models.SlugField(max_length=230, unique=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        limit_choices_to={"parent__isnull": True},
    )
    subcategory = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="subcategory_products",
        limit_choices_to={"parent__isnull": False},
    )
    description = models.TextField(blank=True)
    tags = models.CharField(max_length=500, blank=True)
    price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.00"))]
    )
    original_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    stock = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=5)
    unit = models.CharField(max_length=40, blank=True)
    quantity_label = models.CharField(max_length=100, blank=True)
    brand = models.CharField(max_length=100, blank=True)
    image = models.ImageField(upload_to="products/%Y/%m/", blank=True)
    image_url = models.URLField(max_length=1000, blank=True)
    rating = models.DecimalField(
        max_digits=3, decimal_places=2, default=0, editable=False
    )
    num_reviews = models.PositiveIntegerField(default=0, editable=False)
    is_featured = models.BooleanField(default=False, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    is_organic = models.BooleanField(default=False)
    units_sold = models.PositiveIntegerField(default=0)
    availability_status = models.CharField(max_length=40, blank=True)
    preparation_time = models.CharField(max_length=60, blank=True)
    food_type = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("category", "is_active")),
            models.Index(fields=("subcategory", "is_active")),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gte=0), name="product_price_nonnegative"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_percent__gte=0, discount_percent__lte=100),
                name="product_discount_valid",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "product"
            slug = base
            counter = 2
            while Product.objects.exclude(pk=self.pk).filter(slug=slug).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def current_price(self):
        price = Decimal(str(self.price))
        discount = Decimal(str(self.discount_percent))
        return (price * (Decimal(100) - discount) / Decimal(100)).quantize(
            Decimal("0.01")
        )

    @property
    def total_stock(self):
        if self.variants.exists():
            return sum(v.stock for v in self.variants.filter(is_active=True))
        return self.stock

    @property
    def inventory_status(self):
        if not self.is_active:
            return "Inactive"
        if self.total_stock == 0:
            return "Out of Stock"
        if self.total_stock <= self.low_stock_threshold:
            return "Low Stock"
        return "Active"

    @property
    def inventory_status_class(self):
        return {"Inactive": "inactive", "Out of Stock": "out", "Low Stock": "low"}.get(
            self.inventory_status, "active"
        )

    @property
    def primary_image_url(self):
        primary = self.images.filter(is_primary=True).first() or self.images.first()
        if primary and primary.image:
            return primary.image.url
        if self.image:
            return self.image.url
        return self.image_url

    def refresh_rating(self):
        summary = self.reviews.aggregate(
            average=Avg("rating"), count=models.Count("id")
        )
        self.rating = summary["average"] or 0
        self.num_reviews = summary["count"]
        self.save(update_fields=("rating", "num_reviews", "updated_at"))

    def get_absolute_url(self):
        return reverse("products:detail", args=[self.slug])

    def __str__(self):
        return self.name


class ProductVariant(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="variants"
    )
    size = models.CharField(max_length=30)
    color = models.CharField(max_length=50)
    stock = models.PositiveIntegerField(default=0)
    sku = models.CharField(max_length=80, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("product", "size", "color"), name="unique_product_variant"
            )
        ]

    def __str__(self):
        return f"{self.product.name} — {self.size} / {self.color}"


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="products/%Y/%m/")
    alt_text = models.CharField(max_length=200, blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=False)

    class Meta:
        ordering = ("display_order", "id")


class Wishlist(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wishlist_items",
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="wishlisted_by"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("user", "product"), name="unique_wishlist_product"
            )
        ]
