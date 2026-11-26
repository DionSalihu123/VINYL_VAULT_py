from django.db import transaction

from apps.cart.models import Cart

from .models import Order, OrderItem


class CheckoutError(Exception):
    pass


@transaction.atomic
def create_order(user, shipping_address):
    cart = Cart.objects.select_for_update().filter(user=user).first()
    if not cart:
        raise CheckoutError("Your cart is empty.")

    cart_items = list(
        cart.items.select_related("album").select_for_update()
    )
    if not cart_items:
        raise CheckoutError("Your cart is empty.")

    total = 0
    locked_items = []
    for cart_item in cart_items:
        album = type(cart_item.album).objects.select_for_update().get(
            pk=cart_item.album.pk
        )
        if cart_item.quantity > album.stock_quantity:
            raise CheckoutError(
                f"{album.title} only has {album.stock_quantity} copy/copies in stock."
            )
        total += album.price * cart_item.quantity
        locked_items.append((cart_item, album))

    order = Order.objects.create(
        user=user,
        total_price=total,
        status=Order.Status.PAID,
        shipping_address=shipping_address,
    )

    for cart_item, album in locked_items:
        OrderItem.objects.create(
            order=order,
            album=album,
            album_title=album.title,
            unit_price=album.price,
            quantity=cart_item.quantity,
        )
        album.stock_quantity -= cart_item.quantity
        album.save(update_fields=("stock_quantity",))

    cart.items.all().delete()
    return order
