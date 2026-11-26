from django.contrib import admin
from django.utils.html import format_html

from .models import Album, Artist, Genre


@admin.register(Artist)
class ArtistAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):
    list_display = (
        "cover_thumbnail",
        "title",
        "artist",
        "release_year",
        "price",
        "stock_quantity",
        "condition",
        "is_available",
    )
    list_filter = ("genres", "release_year", "format", "condition")
    search_fields = ("title", "artist__name", "record_label")
    filter_horizontal = ("genres",)
    list_editable = ("price", "stock_quantity")

    @admin.display(description="Cover")
    def cover_thumbnail(self, album):
        if not album.cover_image:
            return "-"
        return format_html(
            '<img src="{}" width="50" height="50" style="object-fit: cover;">',
            album.cover_image.url,
        )
