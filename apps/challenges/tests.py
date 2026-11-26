from decimal import Decimal
from unittest.mock import patch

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

    def test_htmx_request_returns_only_recommendation_result(self):
        response = self.client.post(
            reverse("challenges:challenge"),
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "View album")
        self.assertNotContains(response, "<html")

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

    def test_high_rating_increases_weight_for_shared_genre(self):
        user = get_user_model().objects.create_user(
            username="genrelover",
            password="StrongPass123!",
        )
        AlbumRating.objects.create(user=user, album=self.albums[0], value=5)

        other_genre = Genre.objects.create(name="Other Genre")
        unrelated_album = Album.objects.create(
            title="Unrelated Album",
            artist=self.artist,
            release_year=2005,
            price=Decimal("25.00"),
            stock_quantity=5,
        )
        unrelated_album.genres.add(other_genre)
        self.client.force_login(user)

        with patch(
            "apps.challenges.services.random.choices",
            side_effect=lambda population, weights, k: [population[0]],
        ) as choose:
            self.client.post(reverse("challenges:challenge"))

        candidates = choose.call_args.args[0]
        weights = choose.call_args.kwargs["weights"]
        weights_by_album_id = {
            album.pk: weight for album, weight in zip(candidates, weights)
        }
        self.assertEqual(weights_by_album_id[self.albums[1].pk], 4)
        self.assertEqual(weights_by_album_id[unrelated_album.pk], 1)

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

    def test_authenticated_user_can_reset_challenge_history(self):
        user = get_user_model().objects.create_user(
            username="historyuser",
            password="StrongPass123!",
        )
        self.client.force_login(user)
        self.client.post(reverse("challenges:challenge"))

        response = self.client.post(
            reverse("challenges:challenge"),
            {"reset_history": "1"},
        )

        self.assertRedirects(response, reverse("challenges:challenge"))
        self.assertFalse(ChallengeAttempt.objects.filter(user=user).exists())
        self.assertFalse(
            ChallengeAttempt.objects.filter(
                session_key=self.client.session.session_key
            ).exists()
        )
