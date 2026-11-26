from django.urls import path

from .views import AlbumDetailView, AlbumListView, HomeView

app_name = "catalog"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("albums/", AlbumListView.as_view(), name="album_list"),
    path("albums/<int:pk>/", AlbumDetailView.as_view(), name="album_detail"),
]
