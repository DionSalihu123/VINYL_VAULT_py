from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Album, Artist

from .models import Cart


class CartTests(TestCase):
    def setUp(self):
        artist = Artist.objects.create(name="Cart Artist")
        self.album = Album.objects.create(
            title="Cart Album",
            artist=artist,
            release_year=1999,
            price=Decimal("25.00"),
            stock_quantity=3,
        )

    def test_guest_can_add_and_view_cart(self):
        response = self.client.post(
            reverse("cart:add", args=[self.album.pk]),
            {"quantity": 2},
        )

        self.assertRedirects(response, reverse("cart:cart"))

        cart_response = self.client.get(reverse("cart:cart"))
        self.assertContains(cart_response, "Cart Album")
        self.assertContains(cart_response, "$50")

    def test_guest_cannot_add_more_than_stock(self):
        self.client.post(
            reverse("cart:add", args=[self.album.pk]),
            {"quantity": 3},
        )
        response = self.client.post(
            reverse("cart:add", args=[self.album.pk]),
            {"quantity": 1},
        )

        self.assertRedirects(response, reverse("cart:cart"))
        session_cart = self.client.session["cart"]
        self.assertEqual(session_cart[str(self.album.pk)], 3)

    def test_authenticated_cart_is_persistent(self):
        user = get_user_model().objects.create_user(
            username="cartuser",
            password="StrongPass123!",
        )
        self.client.force_login(user)

        self.client.post(
            reverse("cart:add", args=[self.album.pk]),
            {"quantity": 2},
        )

        cart = Cart.objects.get(user=user)
        item = cart.items.get(album=self.album)
        self.assertEqual(item.quantity, 2)
        self.assertEqual(cart.subtotal, Decimal("50.00"))

    def test_guest_cart_merges_after_login(self):
        self.client.post(
            reverse("cart:add", args=[self.album.pk]),
            {"quantity": 1},
        )
        user = get_user_model().objects.create_user(
            username="mergeduser",
            password="StrongPass123!",
        )

        self.client.post(
            reverse("accounts:login"),
            {"username": "mergeduser", "password": "StrongPass123!"},
        )

        cart = Cart.objects.get(user=user)
        self.assertEqual(cart.items.get(album=self.album).quantity, 1)
        self.assertNotIn("cart", self.client.session)
