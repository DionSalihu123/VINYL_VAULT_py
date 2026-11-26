from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.views import View
from django.views.generic import DetailView, ListView

from apps.cart.models import Cart

from .forms import CheckoutForm
from .models import Order
from .services import CheckoutError, create_order


class CheckoutView(LoginRequiredMixin, View):
    def get(self, request):
        cart = Cart.objects.filter(user=request.user).first()
        cart_items = []
        subtotal = 0
        if cart:
            cart_items = list(cart.items.select_related("album"))
            subtotal = sum(
                (item.line_total for item in cart_items),
                start=0,
            )
        return render(
            request,
            "orders/checkout.html",
            {
                "form": CheckoutForm(),
                "cart_items": cart_items,
                "subtotal": subtotal,
            },
        )

    def post(self, request):
        form = CheckoutForm(request.POST)
        if not form.is_valid():
            cart = Cart.objects.filter(user=request.user).first()
            cart_items = (
                list(cart.items.select_related("album")) if cart else []
            )
            subtotal = sum(
                (item.line_total for item in cart_items),
                start=0,
            )
            return render(
                request,
                "orders/checkout.html",
                {
                    "form": form,
                    "cart_items": cart_items,
                    "subtotal": subtotal,
                },
            )

        try:
            order = create_order(
                request.user,
                form.cleaned_data["shipping_address"],
            )
        except CheckoutError as error:
            messages.warning(request, str(error))
            return redirect("cart:cart")

        messages.success(request, "Your simulated payment was successful.")
        return redirect("orders:confirmation", pk=order.pk)


class OrderHistoryView(LoginRequiredMixin, ListView):
    model = Order
    template_name = "orders/order_history.html"
    context_object_name = "orders"

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related("items")


class OrderConfirmationView(LoginRequiredMixin, DetailView):
    model = Order
    template_name = "orders/confirmation.html"
    context_object_name = "order"

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related(
            "items"
        )
