from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.catalog.models import Album


class ChallengeAttempt(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="challenge_attempts",
        null=True,
        blank=True,
    )
    session_key = models.CharField(max_length=40, blank=True, db_index=True)
    album = models.ForeignKey(
        Album,
        on_delete=models.CASCADE,
        related_name="challenge_attempts",
    )
    criteria = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=("user", "created_at"),
                name="challenge_user_idx",
            ),
            models.Index(
                fields=("session_key", "created_at"),
                name="challenge_session_idx",
            ),
        ]

    def __str__(self):
        return f"Challenge: {self.album.title}"


class AlbumRating(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="album_ratings",
    )
    album = models.ForeignKey(
        Album,
        on_delete=models.CASCADE,
        related_name="ratings",
    )
    value = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("user", "album"),
                name="unique_user_album_rating",
            ),
        ]

    def __str__(self):
        return f"{self.user.username}: {self.album.title} ({self.value}/5)"
