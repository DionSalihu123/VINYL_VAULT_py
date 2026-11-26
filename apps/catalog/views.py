from decimal import Decimal, InvalidOperation

from django.db.models import Q
from django.views.generic import DetailView, ListView, TemplateView

from .models import Album, Genre


class HomeView(TemplateView):
    template_name = "catalog/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        available_albums = (
            Album.objects.filter(stock_quantity__gt=0)
            .select_related("artist")
            .prefetch_related("genres")
        )
        context["featured_albums"] = available_albums.order_by("price")[:4]
        context["recent_albums"] = available_albums.order_by("-created_at")[:8]
        context["genres"] = Genre.objects.all()[:8]
        return context


class AlbumListView(ListView):
    model = Album
    template_name = "catalog/album_list.html"
    context_object_name = "albums"
    paginate_by = 12

    def get_queryset(self):
        queryset = Album.objects.select_related("artist").prefetch_related("genres")

        search = self.request.GET.get("search", "").strip()
        genre_id = self.request.GET.get("genre")
        decade = self.request.GET.get("decade")
        min_price = self.request.GET.get("min_price")
        max_price = self.request.GET.get("max_price")
        sort = self.request.GET.get("sort", "newest")

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(artist__name__icontains=search)
            )
        if genre_id:
            queryset = queryset.filter(genres__id=genre_id)
        if decade:
            try:
                start_year = int(decade)
                queryset = queryset.filter(
                    release_year__gte=start_year,
                    release_year__lt=start_year + 10,
                )
            except ValueError:
                pass
        if min_price:
            try:
                queryset = queryset.filter(price__gte=Decimal(min_price))
            except (ValueError, InvalidOperation):
                pass
        if max_price:
            try:
                queryset = queryset.filter(price__lte=Decimal(max_price))
            except (ValueError, InvalidOperation):
                pass

        sorting_options = {
            "title": "title",
            "price_low": "price",
            "price_high": "-price",
            "year_old": "release_year",
            "year_new": "-release_year",
            "newest": "-created_at",
        }
        return queryset.order_by(sorting_options.get(sort, "-created_at")).distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["genres"] = Genre.objects.all()
        context["decades"] = range(1950, 2030, 10)
        context["filters"] = self.request.GET
        return context


class AlbumDetailView(DetailView):
    model = Album
    template_name = "catalog/album_detail.html"
    context_object_name = "album"
    queryset = Album.objects.select_related("artist").prefetch_related("genres")
