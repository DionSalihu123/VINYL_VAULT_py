from decimal import Decimal
from pathlib import Path
from shutil import copy2

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.catalog.models import Album, Artist, Genre


ALBUM_DATA = [
    ("Aphex Twin", "Richard D. James Album", 1996, "Electronic", "aphex-twin.jpg", "28.50", 8),
    ("A Tribe Called Quest", "The Low End Theory", 1991, "Hip-Hop", "a-tribe-called-quest.jpeg", "31.00", 6),
    ("Beyonce", "Lemonade", 2016, "R&B", "beyonce.jpeg", "34.50", 5),
    ("Black Sabbath", "Paranoid", 1970, "Heavy Metal", "black-sabbath-paranoid.jpeg", "29.00", 7),
    ("Daft Punk", "Discovery", 2001, "Electronic", "daft-punk.jpeg", "32.00", 9),
    ("Dave Brubeck", "Time Out", 1959, "Jazz", "dave-brubeck.JPG", "27.50", 4),
    ("Guns N' Roses", "Use Your Illusion I", 1991, "Rock", "guns-e-roses-use-your-rillusion.jpg", "36.00", 5),
    ("Herbie Hancock", "Head Hunters", 1973, "Jazz Fusion", "herbie-hancock.jpeg", "30.00", 6),
    ("Iron Maiden", "The Number of the Beast", 1982, "Heavy Metal", "iron-maiden-number-of-the-beast.jpeg", "33.50", 8),
    ("John Coltrane", "A Love Supreme", 1965, "Jazz", "john-coltrane.jpeg", "38.00", 4),
    ("Kendrick Lamar", "good kid, m.A.A.d city", 2012, "Hip-Hop", "kendrick-lemar.jpeg", "35.00", 7),
    ("Madonna", "True Blue", 1986, "Pop", "madonna.jpeg", "26.50", 5),
    ("Megadeth", "Rust in Peace", 1990, "Thrash Metal", "megadeth.jpg", "31.50", 6),
    ("Metallica", "Master of Puppets", 1986, "Thrash Metal", "metallic-master-of-puppets.jpeg", "34.00", 8),
    ("Michael Jackson", "Thriller", 1982, "Pop", "michael-jackson.jpg", "33.00", 10),
    ("Miles Davis", "Kind of Blue", 1959, "Jazz", "miles-davis.jpg", "37.50", 5),
    ("Nas", "Illmatic", 1994, "Hip-Hop", "nas-illmatic.jpeg", "32.50", 7),
    ("Nirvana", "Nevermind", 1991, "Alternative Rock", "nirvana.jpg", "30.50", 9),
    ("Pink Floyd", "The Dark Side of the Moon", 1973, "Progressive Rock", "pink-floyd.jpg", "39.00", 6),
    ("Radiohead", "OK Computer", 1997, "Alternative Rock", "radiohead.jpg", "32.50", 8),
    ("Red Hot Chili Peppers", "Californication", 1999, "Alternative Rock", "rhcp-califonication.jpeg", "29.50", 7),
    ("Red Hot Chili Peppers", "Stadium Arcadium", 2006, "Alternative Rock", "rhcp-stadium-arcadium.jpeg", "40.00", 4),
    ("Slayer", "Reign in Blood", 1986, "Thrash Metal", "slayer.jpg", "31.00", 5),
    ("The Beatles", "Abbey Road", 1969, "Rock", "the-beatles.jpg", "36.50", 10),
]


class Command(BaseCommand):
    help = "Seed demo artists, genres, and albums for Vinyl Vault."

    def handle(self, *args, **options):
        source_dir = (
            Path(__file__).resolve().parents[2]
            / "static"
            / "catalog"
            / "covers"
        )
        media_dir = Path(settings.MEDIA_ROOT) / "albums" / "covers"
        media_dir.mkdir(parents=True, exist_ok=True)

        created_albums = 0
        existing_albums = 0

        for artist_name, title, year, genre_name, filename, price, stock in ALBUM_DATA:
            artist, _ = Artist.objects.get_or_create(name=artist_name)
            genre, _ = Genre.objects.get_or_create(name=genre_name)

            source_cover = source_dir / filename
            if not source_cover.is_file():
                self.stderr.write(
                    self.style.WARNING(f"Cover not found: {source_cover}")
                )
                cover_name = None
            else:
                destination_cover = media_dir / filename
                copy2(source_cover, destination_cover)
                cover_name = f"albums/covers/{filename}"

            defaults = {
                "release_year": year,
                "description": f"{title} by {artist_name}.",
                "price": Decimal(price),
                "stock_quantity": stock,
            }
            if cover_name:
                defaults["cover_image"] = cover_name

            album, created = Album.objects.get_or_create(
                title=title,
                artist=artist,
                defaults=defaults,
            )
            album.genres.add(genre)

            if created:
                created_albums += 1
            else:
                existing_albums += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Catalog seeded: {created_albums} albums created, "
                f"{existing_albums} already existed."
            )
        )
