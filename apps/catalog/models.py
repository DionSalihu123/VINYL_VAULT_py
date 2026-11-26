from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Artist(models.Model):
    name = models.CharField(max_length=200, unique=True)
    biography = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class Genre(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class Album(models.Model):
    class Format(models.TextChoices):
        LP = "LP", "LP"
        DOUBLE_LP = "DOUBLE_LP", "Double LP"
        EP = "EP", "EP"
        OTHER = "OTHER", "Other"

    class Condition(models.TextChoices):
        NEW = "NEW", "New"
        USED_EXCELLENT = "USED_EXCELLENT", "Used - Excellent"
        USED_GOOD = "USED_GOOD", "Used - Good"
        USED_FAIR = "USED_FAIR", "Used - Fair"

    title = models.CharField(max_length=200)
    artist = models.ForeignKey(
        Artist,
        on_delete=models.PROTECT,
        related_name="albums",
    )
    genres = models.ManyToManyField(Genre, related_name="albums", blank=True)
    release_year = models.PositiveIntegerField(
        validators=[
            MinValueValidator(1880),
            MaxValueValidator(timezone.now().year),
        ],
    )
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    stock_quantity = models.PositiveIntegerField(default=0)
    cover_image = models.ImageField(
        upload_to="albums/covers/",
        blank=True,
        null=True,
    )
    record_label = models.CharField(max_length=200, blank=True)
    format = models.CharField(
        max_length=20,
        choices=Format.choices,
        default=Format.LP,
    )
    condition = models.CharField(
        max_length=20,
        choices=Condition.choices,
        default=Condition.NEW,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("title", "artist"),
                name="unique_album_title_per_artist",
            ),
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name="album_price_non_negative",
            ),
        ]
        indexes = [
            models.Index(fields=("release_year",), name="album_release_idx"),
            models.Index(fields=("price",), name="album_price_idx"),
        ]

    def __str__(self):
        return f"{self.artist.name} - {self.title}"

    @property
    def is_available(self):
        return self.stock_quantity > 0
