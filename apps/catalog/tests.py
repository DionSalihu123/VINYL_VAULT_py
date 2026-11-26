from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from tempfile import TemporaryDirectory

from .models import Album, Artist, Genre


class CatalogModelTests(TestCase):
    def setUp(self):
        self.artist = Artist.objects.create(
            name="Portishead",
            biography="Trip-hop band from Bristol.",
        )
        self.genre = Genre.objects.create(name="Trip-hop")

    def test_create_album_with_genre(self):
        album = Album.objects.create(
            title="Dummy",
            artist=self.artist,
            release_year=1998,
            description="Second studio album.",
            price=Decimal("29.99"),
            stock_quantity=4,
        )
        album.genres.add(self.genre)

        self.assertEqual(album.__str__(), "Portishead - Dummy")
        self.assertTrue(album.is_available)
        self.assertEqual(album.genres.first(), self.genre)

    def test_duplicate_album_title_per_artist_is_rejected(self):
        Album.objects.create(
            title="Dummy",
            artist=self.artist,
            release_year=1998,
            price=Decimal("29.99"),
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Album.objects.create(
                    title="Dummy",
                    artist=self.artist,
                    release_year=1998,
                    price=Decimal("29.99"),
                )

        self.assertEqual(
            Album.objects.filter(title="Dummy", artist=self.artist).count(),
            1,
        )

    def test_negative_stock_is_rejected(self):
        album = Album(
            title="Glory",
            artist=self.artist,
            release_year=2026,
            price=Decimal("25.00"),
            stock_quantity=-1,
        )

        with self.assertRaises(ValidationError):
            album.full_clean()


class CatalogViewTests(TestCase):
    def setUp(self):
        artist = Artist.objects.create(name="Radiohead")
        genre = Genre.objects.create(name="Alternative Rock")
        self.album = Album.objects.create(
            title="OK Computer",
            artist=artist,
            release_year=1997,
            price=Decimal("32.50"),
            stock_quantity=3,
        )
        self.album.genres.add(genre)

    def test_catalog_page_lists_album(self):
        response = self.client.get(reverse("catalog:album_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "OK Computer")

    def test_search_matches_artist(self):
        response = self.client.get(
            reverse("catalog:album_list"),
            {"search": "Radiohead"},
        )

        self.assertContains(response, "OK Computer")

    def test_decade_filter(self):
        response = self.client.get(
            reverse("catalog:album_list"),
            {"decade": "1990"},
        )

        self.assertContains(response, "OK Computer")

    def test_detail_page_displays_album(self):
        response = self.client.get(
            reverse("catalog:album_detail", args=[self.album.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "OK Computer")
        self.assertContains(response, "3 in stock")


class SeedCatalogCommandTests(TestCase):
    def test_seed_catalog_creates_albums_and_copies_covers(self):
        with TemporaryDirectory() as media_directory:
            with override_settings(MEDIA_ROOT=media_directory):
                call_command("seed_catalog")

                self.assertEqual(Album.objects.count(), 24)
                seeded_album = Album.objects.get(title="OK Computer")
                self.assertEqual(seeded_album.stock_quantity, 8)
                self.assertTrue(seeded_album.cover_image)

                seeded_album.stock_quantity = 2
                seeded_album.save(update_fields=("stock_quantity",))
                call_command("seed_catalog")
                seeded_album.refresh_from_db()
                self.assertEqual(seeded_album.stock_quantity, 2)


class HomeViewTests(TestCase):
    def test_home_page_displays_catalog_entry_points(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Vinyl Vault")
        self.assertContains(response, "Browse catalog")
        self.assertContains(response, "Random Challenge")
