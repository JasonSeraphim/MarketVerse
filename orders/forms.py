from django import forms

from accounts.models import Address

from .models import Order


class CheckoutForm(forms.Form):
    address = forms.ModelChoiceField(queryset=Address.objects.none())
    payment_mode = forms.ChoiceField(
        choices=(("Cash on Delivery", "Cash on Delivery"),)
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields["address"].queryset = user.addresses.all()


class OrderStatusForm(forms.ModelForm):
    note = forms.CharField(max_length=300, required=False)

    class Meta:
        model = Order
        fields = ("status",)
