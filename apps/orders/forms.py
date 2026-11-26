from django import forms


class CheckoutForm(forms.Form):
    shipping_address = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
        max_length=1000,
    )

