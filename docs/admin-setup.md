# Admin setup

Searvo admin access is read-only and enforced by the FastAPI backend.

## First admin

Set this in the Render backend environment:

```bash
ADMIN_EMAILS=you@example.com
```

Use a comma-separated list for multiple admins:

```bash
ADMIN_EMAILS=you@example.com,partner@example.com
```

Then sign in with Google using that email. The backend promotes matching emails to `ADMIN`.
Do not add admin emails to frontend or `NEXT_PUBLIC_` variables.

## Local development

Add the same variable to `backend/.env`:

```bash
ADMIN_EMAILS=you@example.com
```

Run migrations and start the API:

```bash
cd backend
alembic upgrade head
uvicorn app.main:app --reload
```

Start the frontend:

```bash
npm run dev
```

Open:

```text
http://localhost:3000/admin
```

## Admin pages

- `/admin`
- `/admin/users`
- `/admin/users/[id]`
- `/admin/signups`
- `/admin/imports`
- `/admin/system`

The admin API never returns Google tokens, OAuth secrets, raw CSV contents, passwords, or session
cookies.

## Required backend routes

- `GET /api/admin/summary`
- `GET /api/admin/users`
- `GET /api/admin/users/{user_id}`
- `GET /api/admin/signups`
- `GET /api/admin/imports`
- `GET /api/admin/system/health`

Normal users receive `403 Permission denied` from these routes.
