from decimal import Decimal, InvalidOperation
import random

from apps.catalog.models import Album

from .models import AlbumRating, ChallengeAttempt


def recommend_album(request, criteria):
    queryset = Album.objects.filter(stock_quantity__gt=0).select_related("artist").prefetch_related("genres")

    if criteria["genre"]:
        queryset = queryset.filter(genres__id=criteria["genre"])
    if criteria["decade"]:
        try:
            start_year = int(criteria["decade"])
            queryset = queryset.filter(
                release_year__gte=start_year,
                release_year__lt=start_year + 10,
            )
        except ValueError:
            pass
    if criteria["min_price"]:
        try:
            queryset = queryset.filter(price__gte=Decimal(criteria["min_price"]))
        except (InvalidOperation, ValueError):
            pass
    if criteria["max_price"]:
        try:
            queryset = queryset.filter(price__lte=Decimal(criteria["max_price"]))
        except (InvalidOperation, ValueError):
            pass

    seen_ids = set(request.session.get("challenge_album_ids", []))
    if request.user.is_authenticated:
        seen_ids.update(
            ChallengeAttempt.objects.filter(user=request.user).values_list(
                "album_id",
                flat=True,
            )
        )

    session_key = request.session.session_key
    if not session_key:
        request.session.save()
        session_key = request.session.session_key

    seen_ids.update(
        ChallengeAttempt.objects.filter(session_key=session_key).values_list(
            "album_id",
            flat=True,
        )
    )

    candidates = list(queryset.exclude(id__in=seen_ids).distinct())
    if not candidates:
        return None

    weighted_candidates = []
    ratings = {}
    rated_album_genres = {}
    if request.user.is_authenticated:
        ratings = {
            rating.album_id: rating.value
            for rating in AlbumRating.objects.filter(user=request.user).select_related("album")
        }
        rated_album_genres = {
            album_id: set(
                Album.objects.get(id=album_id).genres.values_list("id", flat=True)
            )
            for album_id in ratings
        }

    for album in candidates:
        weight = 1
        album_genres = set(album.genres.values_list("id", flat=True))
        for rated_album_id, value in ratings.items():
            rated_genres = rated_album_genres[rated_album_id]
            shared_genres = album_genres & rated_genres
            if shared_genres:
                weight += 3 if value >= 4 else (-2 if value <= 2 else 0)
        weighted_candidates.append((album, max(weight, 1)))

    album = random.choices(
        [item[0] for item in weighted_candidates],
        weights=[item[1] for item in weighted_candidates],
        k=1,
    )[0]

    seen_ids.add(album.id)
    request.session["challenge_album_ids"] = list(seen_ids)

    ChallengeAttempt.objects.create(
        user=request.user if request.user.is_authenticated else None,
        session_key=session_key,
        album=album,
        criteria=criteria,
    )
    return album
