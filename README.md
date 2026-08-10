# Searvo

Searvo is Klarai's lean SEO workflow app with a Next.js frontend, FastAPI backend,
and Supabase-hosted PostgreSQL.

## Architecture

- Frontend: Next.js App Router, TypeScript, Tailwind, shadcn-style UI components, deployed on Vercel.
- Backend: FastAPI, SQLAlchemy, Alembic migrations, deployed on Render.
- Database: PostgreSQL through Supabase. Use the pooled URL for `DATABASE_URL`; use the direct/session URL for `DIRECT_URL` migrations.
- Auth: backend-created `seo_session` HttpOnly cookie after Google OAuth.
- Google: OAuth is used only to connect Google Search Console and GA4 read-only access. Provider tokens are encrypted before storage.
- Admin: read-only `/admin` area backed by server-side role checks. First admins are bootstrapped through backend `ADMIN_EMAILS`.

Firebase has been removed from the production path.

## Frontend Setup

```bash
npm install
npm run dev
```

Required frontend env:

```bash
NEXT_PUBLIC_SEO_API_BASE=http://localhost:8000
```

`NEXT_PUBLIC_` values are public browser config. Do not put secrets there.

## Backend Setup

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

Required backend env is documented in `backend/.env.example`.

Generate token encryption key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## Database

Run migrations with Alembic. The schema scopes agency-owned rows by `organization_id`,
uses foreign keys, and has uniqueness constraints for retry-safe GSC metrics, GA4 metrics,
content decay tasks, keyword imports, opportunities, signup events, and credit idempotency keys.

## Admin Setup

Set the first admin in the backend environment only:

```bash
ADMIN_EMAILS=you@example.com
```

Then sign in with Google using that email and open `/admin`. See `docs/admin-setup.md`.

## Google OAuth

Configure Google Cloud OAuth redirect URI:

```text
http://localhost:8000/api/auth/google/callback
```

Production should use the Render API URL. Required scopes are Search Console read-only and Analytics read-only.

## Keyword Imports

CSV analysis stays in FastAPI. The import API validates file size, required columns,
formula-like text values, numeric fields, duplicate uploads, and persists import history plus
generated opportunities.

## Tests

```bash
cd backend
.venv/bin/python -m pytest tests
.venv/bin/python -m ruff check .
cd ..
npx tsc --noEmit
npm run lint
npm run build
```

## Deployment

Vercel gets only browser-safe frontend variables. Render gets all private backend variables: database URLs, Google client secret, session secret, token encryption key, and cron secret.

Nightly ingestion should call a protected Render endpoint with `CRON_SECRET`. Do not expose ingestion as an unauthenticated public endpoint.

## Security Notes

Do not commit `.env`, `.env.local`, `.next`, virtualenvs, logs, caches, or generated output. See `SECURITY_ROTATION.md` for rotation status.
