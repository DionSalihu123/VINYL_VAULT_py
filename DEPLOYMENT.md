# Local Docker deployment

1. Copy `.env.example` to `.env`.
2. Replace `SECRET_KEY` and `POSTGRES_PASSWORD` with strong values.
3. Keep `DEBUG=True` for local HTTP testing. Set `DEBUG=False` only when HTTPS
   is configured in front of Django.
3. Start the application:

```bash
docker compose up --build
```

4. Open `http://localhost:8000`.

The web container runs migrations, collects static files, seeds demo data,
and starts Gunicorn. PostgreSQL data and uploaded media are stored in Docker
volumes.

Stop the application with:

```bash
docker compose down
```

To remove database and media data:

```bash
docker compose down -v
```
