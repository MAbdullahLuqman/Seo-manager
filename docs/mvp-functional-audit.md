# Searvo MVP Functional Audit

Date: 2026-08-11

Product: Searvo, a Klarai product.

Verified baseline commands:

- `backend/.venv/bin/python -m pytest backend/tests`: 11 passed.
- `backend/.venv/bin/python -m ruff check backend`: passed.
- `npx tsc --noEmit`: passed.
- `npm run lint`: passed with existing Fast Refresh warnings.
- `npm run build`: passed.

## Actual Architecture

- Frontend: Next.js App Router, TypeScript, Tailwind, shadcn-style components.
- Backend: FastAPI with SQLAlchemy and Alembic.
- Database: PostgreSQL through SQLAlchemy. Supabase is the intended managed Postgres provider.
- Authentication: Google OAuth handled by FastAPI; session stored in an HttpOnly `seo_session` cookie.
- Firebase/Firestore: removed from current production path. No runtime Firebase dependency remains.
- Storage provider: none implemented.
- Backend deployment target: Render.
- Frontend deployment target: Vercel.

## Authentication

Status: Partial

Evidence:

- Frontend login: `src/app/login/login-client.tsx`
- Frontend auth context: `src/context/AuthContext.tsx`
- OAuth start proxy: `src/app/api/google/oauth/start/route.ts`
- Backend OAuth routes: `backend/app/api/auth.py`
- Session validation dependency: `backend/app/api/deps.py`
- User model: `backend/app/models/user.py`
- Google token model: `backend/app/models/google_account.py`
- Tests: `backend/tests/test_phase1.py`

What currently happens:

- Login redirects to backend Google OAuth.
- OAuth callback validates state, exchanges code, fetches Google profile, upserts a `users` row and `google_accounts` row, encrypts provider tokens, and sets `seo_session`.
- Logout clears the cookie.
- `/api/auth/me` returns the safe current user.
- Protected backend task routes reject missing or expired sessions.

Missing or broken:

- No email/password signup.
- No email verification or password reset because Google OAuth is the only provider.
- User profile fields are minimal and do not capture signup source, plan, status, onboarding, timestamps, or product counters.
- No admin authorization dependency yet.
- No account deletion.
- Frontend route protection is not complete; pages can render empty states even unauthenticated.

Severity: Critical

Recommended fix:

- Extend the existing Postgres `users` row into the safe profile record.
- Add idempotent signup/login event creation in the OAuth callback.
- Add server-side admin dependency based on trusted role or `ADMIN_EMAILS`.

## Projects And Workspaces

Status: Missing

Evidence:

- Existing `organizations` table: `backend/app/models/organization.py`
- No `projects` model, route, frontend page, or test found.

What currently happens:

- Each new OAuth user gets an organization named from their email.

Missing or broken:

- Users cannot create websites/projects.
- No project domains, creation dates, deletion/archive, multiple projects, or project ownership checks.

Severity: Critical

Recommended fix:

- Add a minimal `projects` table scoped by `organization_id` and `owner_user_id`.
- Add protected list/create endpoints before building UI-heavy project management.

## Keyword Import

Status: Missing

Evidence:

- No CSV upload component, import route, import model, or persisted dataset history exists.
- `src/lib/seo-data.ts` returns empty placeholder data.

What currently happens:

- Dashboard and keyword pages show empty states.

Missing or broken:

- File selection, validation, column mapping, progress, FastAPI analysis request, persisted import history, and previous result opening are not implemented.

Severity: Critical

Recommended fix:

- Add a backend CSV import endpoint using Python stdlib CSV parsing, size limits, required column validation, safe formula handling, and persisted import summary.
- Keep analysis in FastAPI.

## Analysis Engine

Status: Partial

Evidence:

- Low-hanging keyword frontend predicate: `src/lib/seo-api.ts`
- Content decay helper: `backend/app/services/content_decay.py`
- No FastAPI import-analysis endpoint exists.

What currently happens:

- Frontend can filter in-memory `PageRow` values if rows exist, but rows are currently empty.
- Content decay helper can create/update a task when supplied baseline/recent clicks.

Missing or broken:

- No real import analysis pipeline.
- No persisted opportunity records.
- No winners/losers, cannibalisation, decline from comparable time periods, confidence, effort, or evidence payload.

Severity: High

Recommended fix:

- Add a small backend analysis function for ranking opportunities from imported rows.
- Mark content decay unavailable unless date-comparable periods exist.

## Opportunity Workflow

Status: Missing

Evidence:

- `src/app/keywords/page.tsx` displays transient cards from `getSeoData()`.
- No opportunity table, API, detail page, dismiss/restore, or conversion route exists.

What currently happens:

- No persisted opportunities are created.

Missing or broken:

- Opportunity lifecycle and task conversion are absent.

Severity: High

Recommended fix:

- Add an `opportunities` table scoped to project and organization, with evidence JSON and status.
- Add convert-to-task endpoint with duplicate prevention.

## Tasks And Kanban

Status: Partial

Evidence:

- Task model: `backend/app/models/content_task.py`
- Task API: `backend/app/api/tasks.py`
- Task schema: `backend/app/schemas/content_task.py`
- Tests verify auth and tenant scoping: `backend/tests/test_phase1.py`

What currently happens:

- Authenticated users can list/create/update simple URL tasks in their organization.

Missing or broken:

- No Kanban UI.
- No delete/archive, priority, owner display, due date, notes, evidence, drag/drop, status history, project filtering, or completed date.
- Stages are only `TO_DO`, `IN_PROGRESS`, `DONE`.

Severity: High

Recommended fix:

- Extend task columns minimally for admin/reporting and opportunity conversion.
- Add Kanban UI later; avoid breaking existing statuses.

## Dashboard

Status: Partial

Evidence:

- Main dashboard: `src/app/page.tsx`
- Data source: `src/lib/seo-data.ts`

What currently happens:

- Dashboard renders existing UI but with zero metrics and a clear empty warning.

Missing or broken:

- No project selector, recent imports, analysis failures, due tasks, recently completed tasks, or persisted priority opportunities.

Severity: High

Recommended fix:

- Wire dashboard to real backend summary once import/opportunity data exists.

## Signup Database Records

Status: Partial

Evidence:

- `users` row created/updated in `backend/app/services/google_oauth.py`.
- Unique email index in migration.

What currently happens:

- Repeated OAuth callbacks reuse email and do not create duplicate `users` rows.

Missing or broken:

- Requested profile fields are absent.
- No signup/login event log.
- No product activity counters.

Severity: Critical

Recommended fix:

- Extend `users`; add `signup_events`; update OAuth callback service.

## Signup Event Tracking

Status: Missing

Evidence:

- No event model, table, route, or tests exist.

What currently happens:

- No safe activity event is persisted.

Severity: High

Recommended fix:

- Add a small `signup_events` table for safe product activity metadata.

## Admin Dashboard

Status: Missing

Evidence:

- No `src/app/admin` routes.
- No `/api/admin/*` backend router.
- No admin dependency.

What currently happens:

- Admin users cannot view signups or user activity.

Missing or broken:

- All requested admin pages and APIs are absent.

Severity: Critical

Recommended fix:

- Add read-only FastAPI admin endpoints under `/api/admin`.
- Add Next pages under `/admin`.
- Server-enforce admin via `User.role == ADMIN` and trusted `ADMIN_EMAILS`.

## Security And Permissions

Status: Partial

Evidence:

- Session dependency: `backend/app/api/deps.py`
- Task tenant test: `backend/tests/test_phase1.py`
- CORS config: `backend/app/core/config.py`

What currently happens:

- Task API is session-protected and org-scoped.
- Production wildcard CORS is rejected.

Missing or broken:

- No admin authorization.
- No project/import/opportunity authorization because those flows do not exist.
- No admin access audit log.

Severity: Critical

Recommended fix:

- Add reusable `require_admin` dependency and admin access event logging.

## Post-implementation Update

Implemented in this pass:

- Signup profile rows now include provider ID, role, status, plan, signup/onboarding fields,
  product counters, UTC timestamps, and last login/active timestamps.
- Google OAuth upsert is idempotent for user profiles and signup events.
- Safe signup/activity events are stored in `signup_events`.
- Read-only admin API exists under `/api/admin`.
- Admin pages exist under `/admin`.
- Admin authorization is enforced server-side through `User.role == ADMIN`.
- First admin bootstrap uses backend-only `ADMIN_EMAILS`.
- Projects, keyword imports, opportunities, and opportunity-to-task conversion now have minimal
  protected backend APIs.
- Keyword import analysis remains in FastAPI and validates CSV size, required columns, formula-like
  text values, numeric values, duplicate imports, and malformed files.
- Tests were added for signup idempotency, admin authorization, admin filtering, tenant isolation,
  import validation, analysis persistence, opportunity conversion, and task status persistence.

Still not complete after this pass:

- No polished user-facing project creation/import UI yet.
- No Kanban drag-and-drop UI.
- No opportunity detail/dismiss/restore UI.
- No content decay from comparable import periods.
- No email/password verification, password reset, or account deletion because Google OAuth is the
  current authentication provider.
