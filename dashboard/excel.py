from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils.text import slugify
from openpyxl import load_workbook

from products.models import Category, Product, ProductVariant

SHEETS = {"fashion": "Fashion", "food": "Food", "grocery": "Grocery"}


def _bool(value, default=False):
    if value in (None, ""):
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _decimal(value, default=0):
    try:
        return Decimal(str(value if value not in (None, "") else default))
    except InvalidOperation:
        raise ValueError("Price and discount values must be numeric.")


@transaction.atomic
def import_products(upload, category_slug):
    try:
        workbook = load_workbook(upload, read_only=True, data_only=True)
    except Exception as exc:
        raise ValueError("The uploaded file is not a valid .xlsx workbook.") from exc
    try:
        if category_slug not in SHEETS:
            raise ValueError("Unknown product category.")
        if SHEETS[category_slug] not in workbook.sheetnames:
            raise ValueError(f"Worksheet '{SHEETS[category_slug]}' was not found.")
        sheet = workbook[SHEETS[category_slug]]
        headers = [
            str(v or "").strip() for v in next(sheet.iter_rows(values_only=True), ())
        ]
        required = {"name", "subcategory", "price"}
        if missing := required - set(headers):
            raise ValueError(f"Missing headings: {', '.join(sorted(missing))}.")
        try:
            category = Category.objects.get(slug=category_slug, parent__isnull=True)
        except Category.DoesNotExist as exc:
            raise ValueError("Set up this product category before importing.") from exc
        result = {
            "success": True,
            "processed": 0,
            "created": 0,
            "updated": 0,
            "failed": 0,
            "errors": [],
        }
        for number, values in enumerate(
            sheet.iter_rows(min_row=2, values_only=True), 2
        ):
            if not any(v not in (None, "") for v in values):
                continue
            result["processed"] += 1
            row = dict(zip(headers, values))
            try:
                with transaction.atomic():
                    sub = Category.objects.get(
                        parent=category,
                        name__iexact=str(row.get("subcategory") or "").strip(),
                    )
                    pid = str(row.get("productId") or "").strip().upper()
                    if not pid:
                        prefix = {"fashion": "FASH", "food": "FOOD", "grocery": "GROC"}[
                            category_slug
                        ]
                        pid = f"{prefix}{Product.objects.filter(category=category).count() + 1:03d}"
                        while Product.objects.filter(product_id=pid).exists():
                            pid = f"{prefix}{int(pid[len(prefix) :]) + 1:03d}"
                    defaults = {
                        "name": str(row.get("name") or "").strip(),
                        "category": category,
                        "subcategory": sub,
                        "description": str(row.get("description") or ""),
                        "tags": str(row.get("tags") or ""),
                        "price": _decimal(row.get("price")),
                        "discount_percent": _decimal(row.get("discountPercent")),
                        "unit": str(row.get("unit") or row.get("servingUnit") or ""),
                        "quantity_label": str(row.get("quantityLabel") or ""),
                        "brand": str(row.get("brand") or ""),
                        "image_url": str(row.get("imageUrl") or ""),
                        "is_featured": _bool(row.get("featured")),
                        "is_active": _bool(row.get("active"), True),
                        "is_organic": _bool(row.get("organic")),
                        "availability_status": str(row.get("availabilityStatus") or ""),
                        "preparation_time": str(row.get("preparationTime") or ""),
                        "food_type": str(row.get("foodType") or ""),
                        "stock": int(
                            row.get("stock") or row.get("availableQuantity") or 0
                        ),
                        "low_stock_threshold": int(row.get("lowStockThreshold") or 5),
                    }
                    product = Product.objects.filter(product_id=pid).first()
                    created = product is None
                    if product and product.category_id != category.pk:
                        raise ValueError("Product ID belongs to another category.")
                    product = product or Product(product_id=pid)
                    for field, value in defaults.items():
                        setattr(product, field, value)
                    product.full_clean(exclude=("slug",))
                    product.save()
                    if category_slug == "fashion":
                        variant_ids = []
                        seen_variants = set()
                        for i in range(1, 5):
                            size = str(row.get(f"variant{i}Size") or "").strip()
                            color = str(row.get(f"variant{i}Color") or "").strip()
                            if bool(size) != bool(color):
                                raise ValueError(
                                    "Each variant needs both size and colour."
                                )
                            if size and color:
                                pair = (size.casefold(), color.casefold())
                                if pair in seen_variants:
                                    raise ValueError(
                                        "Each size and colour combination must be unique."
                                    )
                                seen_variants.add(pair)
                                variant, _ = ProductVariant.objects.update_or_create(
                                    product=product,
                                    size=size,
                                    color=color,
                                    defaults={
                                        "stock": int(row.get(f"variant{i}Stock") or 0),
                                        "sku": f"{pid}-{slugify(size)}-{slugify(color)}".upper(),
                                        "is_active": True,
                                    },
                                )
                                variant.full_clean()
                                variant_ids.append(variant.pk)
                        product.variants.exclude(pk__in=variant_ids).update(
                            is_active=False
                        )
                    result["created" if created else "updated"] += 1
            except Exception as exc:
                result["failed"] += 1
                result["success"] = False
                result["errors"].append({"row": number, "message": str(exc)})
    finally:
        workbook.close()
    return result
