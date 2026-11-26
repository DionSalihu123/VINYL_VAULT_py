from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.views.generic import TemplateView, View

from apps.catalog.models import Genre

from .forms import AlbumRatingForm
from .models import ChallengeAttempt
from .services import recommend_album


class ChallengeView(TemplateView):
    template_name = "challenges/challenge.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["genres"] = Genre.objects.all()
        context["decades"] = range(1950, 2030, 10)
        context["album"] = kwargs.get("album")
        context["rating_form"] = AlbumRatingForm()
        return context

    def post(self, request, *args, **kwargs):
        if "reset_history" in request.POST:
            request.session["challenge_album_ids"] = []
            if request.user.is_authenticated:
                ChallengeAttempt.objects.filter(user=request.user).delete()
            session_key = request.session.session_key
            if session_key:
                ChallengeAttempt.objects.filter(session_key=session_key).delete()
            messages.success(request, "Challenge history has been reset.")
            return redirect("challenges:challenge")

        criteria = {
            "genre": request.POST.get("genre") or "",
            "decade": request.POST.get("decade") or "",
            "min_price": request.POST.get("min_price") or "",
            "max_price": request.POST.get("max_price") or "",
        }
        album = recommend_album(request, criteria)

        if album is None:
            context = self.get_context_data(album=None)
            context["no_match"] = True
            if request.headers.get("HX-Request") == "true":
                return render(
                    request,
                    "challenges/_recommendation_result.html",
                    context,
                )
            return self.render_to_response(context)

        context = self.get_context_data(album=album)
        context["no_match"] = False
        if request.headers.get("HX-Request") == "true":
            return render(
                request,
                "challenges/_recommendation_result.html",
                context,
            )
        return self.render_to_response(context)


class AlbumRatingView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        form = AlbumRatingForm(request.POST)
        if form.is_valid():
            form.save_for(request.user)
            messages.success(request, "Your album rating was saved.")
        else:
            messages.error(request, "Please choose a rating from 1 to 5.")
        return redirect("challenges:challenge")
