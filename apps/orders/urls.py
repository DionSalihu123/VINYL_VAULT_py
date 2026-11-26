from django.urls import path

from .views import (
    CheckoutView,
    OrderConfirmationView,
    OrderHistoryView,
)

app_name = "orders"

urlpatterns = [
    path("checkout/", CheckoutView.as_view(), name="checkout"),
    path("history/", OrderHistoryView.as_view(), name="history"),
    path("<int:pk>/confirmation/", OrderConfirmationView.as_view(), name="confirmation"),
]
