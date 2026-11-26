from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from .services import SESSION_CART_KEY, merge_guest_cart


@receiver(user_logged_in)
def merge_cart_after_login(sender, request, user, **kwargs):
    session_cart = request.session.get(SESSION_CART_KEY, {})
    merge_guest_cart(user, session_cart)
    request.session.pop(SESSION_CART_KEY, None)
