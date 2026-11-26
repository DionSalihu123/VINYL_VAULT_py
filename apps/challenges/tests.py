from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Album, Artist, Genre

from .models import AlbumRating, ChallengeAttempt


class RandomAlbumChallengeTests(TestCase):
    def setUp(self):
        self.artist = Artist.objects.create(name="Test Artist")
        self.genre = Genre.objects.create(name="Test Genre")
        self.albums = []
        for index in range(3):
            album = Album.objects.create(
                title=f"Test Album {index}",
                artist=self.artist,
                release_year=1990 + index,
                price=Decimal("20.00") + index,
                stock_quantity=5,
            )
            album.genres.add(self.genre)
            self.albums.append(album)

    def test_challenge_returns_matching_available_album(self):
        response = self.client.post(
            reverse("challenges:challenge"),
            {
                "genre": str(self.genre.pk),
                "decade": "1990",
                "min_price": "20",
                "max_price": "30",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context["album"])
        self.assertTrue(response.context["album"].is_available)

    def test_challenge_does_not_repeat_album_in_session(self):
        first = self.client.post(reverse("challenges:challenge"))
        first_album = first.context["album"]

        second = self.client.post(reverse("challenges:challenge"))
        second_album = second.context["album"]

        self.assertNotEqual(first_album.pk, second_album.pk)

    def test_challenge_records_attempt_and_exhaustion(self):
        for _ in range(3):
            response = self.client.post(reverse("challenges:challenge"))
            self.assertIsNotNone(response.context["album"])

        exhausted = self.client.post(reverse("challenges:challenge"))

        self.assertTrue(exhausted.context["no_match"])
        self.assertEqual(
            ChallengeAttempt.objects.filter(session_key__isnull=False).count(),
            3,
        )

    def test_authenticated_user_can_save_rating(self):
        user = get_user_model().objects.create_user(
            username="collector",
            password="StrongPass123!",
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse("challenges:rate"),
            {
                "album": str(self.albums[0].pk),
                "value": "5",
            },
        )

        self.assertRedirects(response, reverse("challenges:challenge"))
        rating = AlbumRating.objects.get(user=user, album=self.albums[0])
        self.assertEqual(rating.value, 5)

    def test_out_of_stock_album_is_not_recommended(self):
        unavailable = self.albums[0]
        unavailable.stock_quantity = 0
        unavailable.save()

        response = self.client.post(
            reverse("challenges:challenge"),
            {"genre": str(self.genre.pk)},
        )

        album = response.context["album"]
        self.assertNotEqual(album.pk, unavailable.pk)
