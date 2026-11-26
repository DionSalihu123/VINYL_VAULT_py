from django.urls import path

from .views import AlbumRatingView, ChallengeView

app_name = "challenges"

urlpatterns = [
    path("", ChallengeView.as_view(), name="challenge"),
    path("rate/", AlbumRatingView.as_view(), name="rate"),
]
