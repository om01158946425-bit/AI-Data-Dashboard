# Deploying DataVision

## Run with Docker
1. Copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` and `JWT_SECRET` (the app refuses to start in production without a JWT secret).
2. `docker compose up -d --build`
3. Open `http://localhost:8080` (change with `WEB_PORT`).

## HTTPS and a domain
The `web` container speaks plain HTTP. Put a TLS terminator in front of it (Caddy, Traefik, or a cloud load balancer / Cloudflare) and point your domain at that.
The terminator must forward to `web`; do not expose the `backend` or `db` ports.

## Backups
- Database: `docker compose exec db pg_dump -U datavision datavision > backup.sql`
- Original uploaded files live in the `uploads` volume; back it up together with the database.

## Limits you should know about
- Rate limiting is in memory, per process. Keep a single backend worker, or move the counters to Redis before scaling out.
- Tables are created automatically at startup. Alembic migrations are not set up yet; add them before changing the schema on a live database.
- Uploaded files are analysed in the request itself, so very large files are slow. Background workers (Celery/Redis) are still to do.
