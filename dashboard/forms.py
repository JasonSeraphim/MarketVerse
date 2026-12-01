from django import forms
from django.core.validators import FileExtensionValidator


class WorkbookForm(forms.Form):
    workbook = forms.FileField(validators=[FileExtensionValidator(("xlsx",))])

    def clean_workbook(self):
        file = self.cleaned_data["workbook"]
        if file.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Workbook size must be 5 MB or less.")
        return file


class VariantForm(forms.Form):
    size = forms.CharField(max_length=30)
    color = forms.CharField(max_length=50)
    stock = forms.IntegerField(min_value=0)


def validate_variants(data):
    indices = sorted({key[5:] for key in data if key.startswith("size_")})
    if not indices or len(indices) > 50:
        raise forms.ValidationError("Enter between 1 and 50 fashion variants.")
    variants = []
    seen = set()
    for index in indices:
        form = VariantForm(
            {
                "size": data.get(f"size_{index}", ""),
                "color": data.get(f"colour_{index}", ""),
                "stock": data.get(f"stock_{index}") or 0,
            }
        )
        if not form.is_valid():
            raise forms.ValidationError(
                " ".join(error for errors in form.errors.values() for error in errors)
            )
        variant = form.cleaned_data
        pair = (variant["size"].casefold(), variant["color"].casefold())
        if pair in seen:
            raise forms.ValidationError(
                "Each size and colour combination must be unique."
            )
        seen.add(pair)
        variants.append(variant)
    return variants
