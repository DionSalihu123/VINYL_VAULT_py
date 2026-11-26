from django import forms

from apps.catalog.models import Album

from .models import AlbumRating


class AlbumRatingForm(forms.Form):
    album = forms.ModelChoiceField(queryset=Album.objects.all())
    value = forms.TypedChoiceField(
        choices=((1, "1 - Poor"), (2, "2"), (3, "3"), (4, "4"), (5, "5 - Excellent")),
        coerce=int,
    )

    def save_for(self, user):
        album = self.cleaned_data["album"]
        value = self.cleaned_data["value"]
        rating, _ = AlbumRating.objects.update_or_create(
            user=user,
            album=album,
            defaults={"value": value},
        )
        return rating
