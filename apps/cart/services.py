from django.db import transaction

from apps.catalog.models import Album

from .models import Cart, CartItem


SESSION_CART_KEY = "cart"


def get_session_cart(request):
    return request.session.setdefault(SESSION_CART_KEY, {})


def add_guest_item(request, album, quantity=1):
    session_cart = get_session_cart(request)
    album_id = str(album.pk)
    current_quantity = int(session_cart.get(album_id, 0))
    requested_quantity = current_quantity + quantity

    if requested_quantity > album.stock_quantity:
        return False, current_quantity

    session_cart[album_id] = requested_quantity
    request.session.modified = True
    return True, requested_quantity


def update_guest_item(request, album, quantity):
    session_cart = get_session_cart(request)
    album_id = str(album.pk)
    if quantity < 1:
        session_cart.pop(album_id, None)
        request.session.modified = True
        return True
    if quantity > album.stock_quantity:
        return False
    session_cart[album_id] = quantity
    request.session.modified = True
    return True


def remove_guest_item(request, album):
    session_cart = get_session_cart(request)
    session_cart.pop(str(album.pk), None)
    request.session.modified = True


@transaction.atomic
def add_authenticated_item(user, album, quantity=1):
    cart, _ = Cart.objects.select_for_update().get_or_create(user=user)
    item = CartItem.objects.filter(cart=cart, album=album).first()
    current_quantity = item.quantity if item else 0
    requested_quantity = current_quantity + quantity

    if requested_quantity > album.stock_quantity:
        return False, current_quantity

    if item:
        item.quantity = requested_quantity
        item.save(update_fields=("quantity",))
    else:
        CartItem.objects.create(
            cart=cart,
            album=album,
            quantity=requested_quantity,
        )
    return True, requested_quantity


@transaction.atomic
def update_authenticated_item(user, album, quantity):
    cart, _ = Cart.objects.select_for_update().get_or_create(user=user)
    item = CartItem.objects.filter(cart=cart, album=album).first()
    if item is None:
        return quantity == 0
    if quantity < 1:
        item.delete()
        return True
    if quantity > album.stock_quantity:
        return False
    item.quantity = quantity
    item.save(update_fields=("quantity",))
    return True


@transaction.atomic
def remove_authenticated_item(user, album):
    cart = Cart.objects.filter(user=user).first()
    if cart:
        CartItem.objects.filter(cart=cart, album=album).delete()


@transaction.atomic
def merge_guest_cart(user, session_cart):
    if not session_cart:
        return
    cart, _ = Cart.objects.select_for_update().get_or_create(user=user)

    for album_id, quantity in session_cart.items():
        album = Album.objects.filter(pk=album_id).first()
        if not album:
            continue
        item = CartItem.objects.filter(cart=cart, album=album).first()
        merged_quantity = quantity
        if item:
            merged_quantity = item.quantity + quantity
        merged_quantity = min(merged_quantity, album.stock_quantity)
        if merged_quantity < 1:
            continue
        if item:
            item.quantity = merged_quantity
            item.save(update_fields=("quantity",))
        else:
            CartItem.objects.create(
                cart=cart,
                album=album,
                quantity=merged_quantity,
            )
