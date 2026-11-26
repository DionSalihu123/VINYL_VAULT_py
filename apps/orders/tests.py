from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from apps.cart.models import Cart
from apps.catalog.models import Album, Artist

from .models import Order
from .services import CheckoutError, create_order


class CheckoutTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="buyer",
            password="StrongPass123!",
        )
        artist = Artist.objects.create(name="Checkout Artist")
        self.album = Album.objects.create(
            title="Checkout Album",
            artist=artist,
            release_year=2001,
            price=Decimal("30.00"),
            stock_quantity=2,
        )
        cart = Cart.objects.create(user=self.user)
        cart.items.create(album=self.album, quantity=1)

    def test_successful_checkout_creates_snapshot_and_reduces_stock(self):
        order = create_order(self.user, "Test Street 12")

        self.assertEqual(order.status, Order.Status.PAID)
        item = order.items.get()
        self.assertEqual(item.album_title, "Checkout Album")
        self.assertEqual(item.unit_price, Decimal("30.00"))
        self.album.refresh_from_db()
        self.assertEqual(self.album.stock_quantity, 1)
        self.assertFalse(Cart.objects.get(user=self.user).items.exists())

    def test_checkout_rejects_quantity_above_stock(self):
        cart = Cart.objects.get(user=self.user)
        cart_item = cart.items.get(album=self.album)
        cart_item.quantity = 3
        cart_item.save()

        with self.assertRaises(CheckoutError):
            create_order(self.user, "Test Street 12")

        self.album.refresh_from_db()
        self.assertEqual(self.album.stock_quantity, 2)
        self.assertEqual(Order.objects.filter(user=self.user).count(), 0)

    def test_checkout_view_requires_login(self):
        response = self.client.get(reverse("orders:checkout"))

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('orders:checkout')}",
        )

    def test_user_can_view_only_own_order_history(self):
        order = create_order(self.user, "Test Street 12")
        other_user = get_user_model().objects.create_user(
            username="other",
            password="StrongPass123!",
        )

        self.client.force_login(self.user)
        response = self.client.get(reverse("orders:history"))
        self.assertContains(response, f"Order #{order.pk}")

        self.client.force_login(other_user)
        response = self.client.get(reverse("orders:history"))
        self.assertNotContains(response, f"Order #{order.pk}")


@skipUnless(
    connection.vendor == "postgresql",
    "Row-lock concurrency requires PostgreSQL.",
)
class ConcurrentCheckoutTests(TransactionTestCase):
    reset_sequences = True

    def test_only_one_buyer_can_purchase_the_last_copy(self):
        artist = Artist.objects.create(name="Concurrent Checkout Artist")
        album = Album.objects.create(
            title="Last Copy",
            artist=artist,
            release_year=2001,
            price=Decimal("30.00"),
            stock_quantity=1,
        )
        buyers = [
            get_user_model().objects.create_user(
                username=f"buyer-{index}",
                password="StrongPass123!",
            )
            for index in range(2)
        ]
        for buyer in buyers:
            cart = Cart.objects.create(user=buyer)
            cart.items.create(album=album, quantity=1)

        start_together = Barrier(2)

        def place_order(user_id):
            close_old_connections()
            try:
                buyer = get_user_model().objects.get(pk=user_id)
                start_together.wait(timeout=10)
                try:
                    create_order(buyer, "Test address")
                    return "success"
                except CheckoutError:
                    return "out_of_stock"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(place_order, [buyer.pk for buyer in buyers]))

        album.refresh_from_db()
        self.assertCountEqual(results, ["success", "out_of_stock"])
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(album.stock_quantity, 0)
