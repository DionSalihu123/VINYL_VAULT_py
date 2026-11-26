from django.urls import path

from .views import (
    AddToCartView,
    RemoveFromCartView,
    UpdateCartItemView,
    cart_view,
)

app_name = "cart"

urlpatterns = [
    path("", cart_view, name="cart"),
    path("add/<int:pk>/", AddToCartView.as_view(), name="add"),
    path("update/<int:pk>/", UpdateCartItemView.as_view(), name="update"),
    path("remove/<int:pk>/", RemoveFromCartView.as_view(), name="remove"),
]
