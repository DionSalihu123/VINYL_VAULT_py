from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.catalog.models import Album

from .models import Cart, CartItem
from .services import (
    add_authenticated_item,
    add_guest_item,
    remove_authenticated_item,
    remove_guest_item,
    update_authenticated_item,
    update_guest_item,
)


def cart_contents(request):
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).prefetch_related(
            "items__album"
        ).first()
        if cart:
            return [
                {
                    "album": item.album,
                    "quantity": item.quantity,
                    "line_total": item.line_total,
                }
                for item in cart.items.all()
            ], cart.subtotal
        return [], 0

    cart = request.session.get("cart", {})
    contents = []
    total = 0
    for album_id, quantity in cart.items():
        album = Album.objects.filter(pk=album_id).first()
        if not album:
            continue
        line_total = album.price * quantity
        total += line_total
        contents.append(
            {
                "album": album,
                "quantity": quantity,
                "line_total": line_total,
            }
        )
    return contents, total


def cart_view(request):
    items, subtotal = cart_contents(request)
    return render(
        request,
        "cart/cart.html",
        {"cart_items": items, "subtotal": subtotal},
    )


class AddToCartView(View):
    def post(self, request, pk):
        album = get_object_or_404(Album, pk=pk)
        try:
            quantity = max(1, int(request.POST.get("quantity", 1)))
        except ValueError:
            quantity = 1

        if request.user.is_authenticated:
            success, quantity_in_cart = add_authenticated_item(
                request.user,
                album,
                quantity,
            )
        else:
            success, quantity_in_cart = add_guest_item(
                request,
                album,
                quantity,
            )

        if success:
            messages.success(request, f"{album.title} was added to your cart.")
        else:
            messages.warning(
                request,
                f"Only {album.stock_quantity} copy/copies of {album.title} "
                f"are available.",
            )
        return redirect("cart:cart")


class UpdateCartItemView(View):
    def post(self, request, pk):
        album = get_object_or_404(Album, pk=pk)
        try:
            quantity = int(request.POST.get("quantity", 1))
        except ValueError:
            quantity = 1

        if request.user.is_authenticated:
            success = update_authenticated_item(
                request.user,
                album,
                quantity,
            )
        else:
            success = update_guest_item(request, album, quantity)

        if not success:
            messages.warning(
                request,
                f"Only {album.stock_quantity} copy/copies are available.",
            )
        return redirect("cart:cart")


class RemoveFromCartView(View):
    def post(self, request, pk):
        album = get_object_or_404(Album, pk=pk)
        if request.user.is_authenticated:
            remove_authenticated_item(request.user, album)
        else:
            remove_guest_item(request, album)
        messages.success(request, f"{album.title} was removed from your cart.")
        return redirect("cart:cart")
