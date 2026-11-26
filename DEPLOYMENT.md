# Local Docker deployment

1. Copy `.env.example` to `.env`.
2. Replace `SECRET_KEY` and `POSTGRES_PASSWORD` with strong values.
3. Keep `DEBUG=True` for local HTTP testing. Set `DEBUG=False` only when HTTPS
   is configured in front of Django.
4. Start the application:

```bash
docker compose up --build
```

5. Add demo albums once to a new database:

```bash
docker compose exec web uv run python manage.py seed_catalog
```

6. Create an administrator account:

```bash
docker compose exec web uv run python manage.py createsuperuser
```

7. Open `http://localhost:8000`.

The web container runs migrations, collects static files and starts Gunicorn.
Demo data is seeded separately so restarting the application cannot reset
stock or overwrite catalog changes. PostgreSQL data and uploaded media are
stored in Docker volumes.

Stop the application with:

```bash
docker compose down
```

To remove database and media data:

```bash
docker compose down -v
```
