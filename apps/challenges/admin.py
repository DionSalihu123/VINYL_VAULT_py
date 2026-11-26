from django.contrib import admin
 
from .models import AlbumRating, ChallengeAttempt


@admin.register(ChallengeAttempt)
class ChallengeAttemptAdmin(admin.ModelAdmin):
    list_display = ("album", "user", "session_key", "created_at")
    list_filter = ("created_at",)
    search_fields = ("album__title", "album__artist__name", "user__username")


@admin.register(AlbumRating)
class AlbumRatingAdmin(admin.ModelAdmin):
    list_display = ("album", "user", "value", "updated_at")
    list_filter = ("value",)
    search_fields = ("album__title", "album__artist__name", "user__username")
