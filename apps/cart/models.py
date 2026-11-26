from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.catalog.models import Album


class Cart(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cart",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart for {self.user.username}"

    @property
    def subtotal(self):
        return sum(
            (item.line_total for item in self.items.select_related("album")),
            start=0,
        )


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
    )
    album = models.ForeignKey(
        Album,
        on_delete=models.PROTECT,
        related_name="cart_items",
    )
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("cart", "album"),
                name="unique_album_per_cart",
            ),
        ]

    def __str__(self):
        return f"{self.quantity} x {self.album.title}"

    @property
    def line_total(self):
        return self.album.price * self.quantity
