from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import AddressForm, SignupForm


def signup(request):
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("products:homepage")
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def profile(request):
    form = AddressForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        address = form.save(commit=False)
        address.user = request.user
        if address.is_default:
            request.user.addresses.update(is_default=False)
        address.save()
        return redirect("accounts:profile")
    return render(
        request,
        "accounts/profile.html",
        {"form": form, "addresses": request.user.addresses.all()},
    )
