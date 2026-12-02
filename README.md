# Portfolio Site Maker

A platform where a user fills in a form about themselves, **Google Gemini** writes the copy for each section, the user picks a theme and colors, sees a live preview, edits sections with natural-language prompts, and downloads a clean static HTML/CSS site.

- **Backend:** Django + Django REST Framework + JWT, PostgreSQL, Gemini (`google-genai`)
- **Frontend:** Vite + React
- **Full plan:** see [plan.md](plan.md)

## Project structure (current)

```
personal portfolio/
├── .gitignore                  # ignores .env, venvs, __pycache__, *.sqlite3
├── plan.md                     # full build plan
├── models.md                   # all models, app by app
├── api.md                      # all API endpoints, app by app
├── README.md                   # this file — progress log
├── backend/
│   ├── myvenv/                 # Python virtualenv (git-ignored)
│   ├── requirements.txt
│   └── portfolio/              # Django project root
│       ├── .env                # secrets (git-ignored)
│       ├── manage.py
│       ├── accounts/           # custom User, register/login/me API, tests
│       ├── config/             # portfolio models, schemas, API, themes, renderer, exporter, site templates
│       ├── ai/                 # Gemini client, prompts, section generators
│       └── portfolio/          # settings.py, urls.py, wsgi.py, asgi.py
└── frontend/
    └── portfolio_site/         # Vite + React app
        └── src/                # api.js, auth/, lib/, components/ (editor/, toast/), pages/ (Login, Register, Dashboard, Editor)
```

---

## Progress log

Every piece of work on this project is recorded here, in order. New entries are added at the bottom.

### 1. Project planning
- Wrote [plan.md](plan.md): architecture, data model (Portfolio, Section, SectionRevision, Asset), API endpoints, 13 phased milestones, and build order.
- Chose Gemini as the AI provider; sections are stored as structured JSON and rendered with Django templates.

### 2. Repository setup
- Created the project folders `backend/` and `frontend/`.
- Added a root [.gitignore](.gitignore) for `.env` files, virtualenvs (`myvenv/`, `venv/`), Python cache files and local SQLite databases.
- Git repository initialized on branch `master` (no commits yet).

### 3. Backend environment
- Created the Python virtualenv `backend/myvenv/`.
- Added [backend/requirements.txt](backend/requirements.txt) and installed: Django 6.1.2, djangorestframework 3.18.3, djangorestframework-simplejwt 5.5.1, django-cors-headers 4.9.0, python-dotenv 1.2.4, psycopg[binary] 3.3.6, Pillow 12.3.0, jsonschema 4.26.0, google-genai 2.30.1.

### 4. Django project & settings
- Created the Django project `portfolio` in [backend/portfolio/](backend/portfolio/).
- [settings.py](backend/portfolio/portfolio/settings.py):
  - Loads secrets from `backend/portfolio/.env` with `python-dotenv`.
  - `SECRET_KEY`, `DEBUG` and `ALLOWED_HOSTS` come from environment variables.
  - Database switched to **PostgreSQL** (`POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`).
  - Added `rest_framework` to `INSTALLED_APPS`.
  - DRF defaults: JWT authentication and `IsAuthenticated` permission on all endpoints.
  - Console email backend for development.

### 5. JWT authentication
- [urls.py](backend/portfolio/portfolio/urls.py) endpoints:
  - `POST /api/token/` — get access + refresh tokens
  - `POST /api/token/refresh/` — refresh an access token
  - `GET /api/me/` — current user (id, username)
  - `/admin/` — Django admin
- [views.py](backend/portfolio/portfolio/views.py): `CurrentUserView` returns the logged-in user.
- [tests.py](backend/portfolio/portfolio/tests.py): tests that the token endpoint returns tokens and that `/api/me/` returns 401 without a token and 200 with a valid one.

### 6. Frontend scaffold
- Created the Vite + React (JavaScript) app in [frontend/portfolio_site/](frontend/portfolio_site/) with ESLint; dependencies installed.
- Still the default Vite starter page — no custom UI yet.

### 7. Environment file
- Added `backend/portfolio/.env` (git-ignored) with the keys settings.py reads: `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`. Values are placeholders to fill in.

### 8. PostgreSQL connected
- Fixed `password authentication failed for user "postgres"`: `.env` still had the placeholder password; replaced with the real one.
- Confirmed connection to PostgreSQL 18.6 on `localhost:5432`; database `portfolio` exists.
- Ran `python manage.py migrate` (from `backend/portfolio/`): all built-in migrations applied, 10 tables created (`auth_*`, `django_*`).

### 9. Models & API reference docs
- Added [models.md](models.md): every model by app. `accounts` uses the built-in `User`. `portfolios` has `Portfolio`, `Section`, `SectionRevision` and `Asset`, with fields, types and JSON shapes for `raw_input`, `theme` and each section's `content`. `ai` has an optional `AIRequestLog`.
- Added [api.md](api.md): every endpoint by app (`accounts`, `portfolios`, `ai`) with request/response examples, status (exists / to build), common error codes and build order.

### 10. `accounts` app: register & login API
- Created the [accounts](backend/portfolio/accounts/) app with a **custom `User`** model (`AbstractUser` + unique `email` + `gender`). Users log in with **email** (`USERNAME_FIELD = 'email'`); emails are stored lowercase.
  - `gender` choices: `female`, `male`, `other`, `prefer_not_to_say`.
  - `AUTH_USER_MODEL = 'accounts.User'`. The database held only Django's built-in tables with 0 users, so those were dropped and all migrations re-applied fresh.
- Endpoints, now under `/api/auth/` ([accounts/urls.py](backend/portfolio/accounts/urls.py)):
  - `POST /api/auth/register/`: `{username, email, gender, password}` → `201 {user, access, refresh}`. Duplicate email/username is checked case-insensitively, and Django's password validators run.
  - `POST /api/auth/login/`: `{email, password}` → `200 {user, access, refresh}`, or `401 "Email or password is incorrect."`
  - `POST /api/auth/token/refresh/` and `GET /api/auth/me/` (moved from `/api/token/…` and `/api/me/`).
- Removed the old `portfolio/views.py` and `portfolio/tests.py`; their tests moved to [accounts/tests.py](backend/portfolio/accounts/tests.py) (8 tests, all passing).
- Settings: `corsheaders` enabled (`CORS_ALLOWED_ORIGINS` defaults to the Vite dev server `http://localhost:5173`; override it in `.env`). JWT access token lasts 30 min and the refresh token 7 days. Register and login are rate-limited to 20 requests per minute.
- User admin registered with email, username and gender.

### 11. Frontend: register & login pages
- Added `react-router-dom`. Routes: `/register`, `/login` (guests only), `/` (signed-in only; shows the account and a log-out button).
- [src/api.js](frontend/portfolio_site/src/api.js): fetch wrapper (base URL from `VITE_API_URL`, default `http://localhost:8000/api`; see [.env.example](frontend/portfolio_site/.env.example)) that maps DRF errors to field messages.
- [src/auth/](frontend/portfolio_site/src/auth/): `AuthProvider` keeps tokens + user in `localStorage`, checks the token on load and refreshes it when it has expired.
- Design uses terracotta `#C4522D`, olive `#6B7C3D` and sand `#F2D7B6` with the Bricolage Grotesque font. It's a split layout: on the olive side, a "paper cut-out" mock portfolio (hero / skills / projects) that updates live with the username and gender typed on the register page; on the sand side, the form. It has gender pill buttons, a show/hide password toggle, inline field errors, a single page-load animation (turned off for reduced-motion users), and a single-column mobile layout.
- Removed the Vite starter `App.css` and starter markup; `npm run lint` and `npm run build` pass.

### 12. Login & register use SimpleJWT's `TokenObtainPairView`
- `POST /api/auth/login/` is now SimpleJWT's stock `TokenObtainPairView` (no custom serializer): `{email, password}` → `{access, refresh}`. The custom `LoginSerializer` and `RefreshView` wrapper were removed, and `token/refresh/` uses the stock `TokenRefreshView`.
- `POST /api/auth/register/` now only creates the account and returns the user (`201`). Tokens come from the login endpoint.
- Added a custom `UserManager` whose `get_by_natural_key` matches email case-insensitively, so the stock view still accepts `Jane@Example.com` (migration `accounts.0002_alter_user_managers`).
- Rate limit is now DRF's `AnonRateThrottle` (`20/min` for logged-out requests), since the stock view has no `throttle_scope`.
- Frontend [AuthProvider](frontend/portfolio_site/src/auth/AuthProvider.jsx): login gets the tokens, then loads the user from `/auth/me/`. Register creates the account, then logs in the same way. A `401` from login still shows "Email or password is incorrect."
- Tests updated (9, all passing), including register followed by getting tokens.

### 13. `config` app: portfolio models
- The `config` app (created by hand) holds the models [models.md](models.md) planned for the `portfolios` app. Fixed [config/apps.py](backend/portfolio/config/apps.py), which still had `name = 'portfolios'`, and added `'config'` to `INSTALLED_APPS`.
- [config/models.py](backend/portfolio/config/models.py):
  - `Portfolio`: owner, title, unique `slug` (generated from the title, with `-2`, `-3`… added if taken), `raw_input`, `theme` (defaults from `default_theme()`), timestamps.
  - `Section`: type (`hero`/`skills`/`experience`/`projects`/`contact`/`custom`), order, visible, `content`, timestamps; index on `(portfolio, order)`. `clean()` validates `content` against the type's schema and reports the failing field path (e.g. `groups.0.items.0.level`). `snapshot(source, prompt)` saves a revision.
  - `SectionRevision`: content snapshot, prompt, source (`generate`/`regenerate`/`prompt_edit`/`manual`/`revert`).
  - `Asset`: image upload to `media/assets/YYYY/MM/`, kind (`avatar`/`project`/`other`), alt text.
- [config/schemas.py](backend/portfolio/config/schemas.py): JSON Schema per section type, limited to the subset Gemini supports so the same schema can be used for AI output later.
- Settings: `MEDIA_URL = 'media/'`, `MEDIA_ROOT = backend/portfolio/media/` (git-ignored); uploads are served at `/media/` when `DEBUG` is on.
- All four models registered in the admin (portfolio page shows its sections and assets inline; section page shows its revisions).
- Migration `config.0001_initial` applied. 6 new model tests; all 15 tests pass.
- Not built: the optional `AIRequestLog` (it belongs to the future `ai` app).

### 14. `Section.type` choices as a tuple
- Replaced the `Section.SectionType` `TextChoices` class with a plain tuple `Section.SECTION_TYPE_CHOICES`. Same values, so no migration was needed; config tests pass.

### 15. `config` app APIs (everything in api.md section 2)
- [config/views.py](backend/portfolio/config/views.py) + [config/urls.py](backend/portfolio/config/urls.py) (DRF router, mounted at `/api/`). Every query is filtered by owner, so other users' data returns `404`. `PUT` is disabled; use `PATCH`.
  - **Portfolios:** list, create, detail (with sections), PATCH (`raw_input` merges by top-level key; `theme` merges, and changing `preset` resets to that preset's colors/fonts), delete.
  - **Sections:** list / add (`order` defaults to the end), detail, PATCH `content`/`visible` (a content change saves a `manual` revision; type can't change), delete, `sections/reorder/` (must list every id exactly once).
  - **Revisions:** list (newest first), `revert/{rev_id}/` (saved as a new `revert` revision).
  - **Generation (Gemini):** `generate/` (all five types or a `types` list, run in parallel; existing sections of a type are updated in place), `regenerate/` (not for `custom`), `edit-prompt/`. All three are limited to 30/hour per user and return `{..., revision_id}` or the generated sections.
  - **Assets:** list, upload (multipart, image only, max 5 MB), delete (also removes the file).
  - **Preview** (`text/html`, CSS inlined, absolute image URLs) and **export** (`<slug>.zip` with `index.html`, `styles.css`, `assets/`, `README.txt`).
- Rendering: [themes.py](backend/portfolio/config/themes.py) (6 presets, `mode` light/dark, theme → `:root` CSS variables), [renderer.py](backend/portfolio/config/renderer.py), templates in [config/templates/site/](backend/portfolio/config/templates/site/) (semantic HTML, no JavaScript), [exporter.py](backend/portfolio/config/exporter.py). Content is autoescaped and links other than `http(s)`, `mailto:`, `#` and `/` are dropped, so AI or user content can't inject scripts.
- New `ai` app (service layer only, no models yet): [ai/client.py](backend/portfolio/ai/client.py) (`generate_json()` with structured output, retries on 429/5xx/timeouts, errors mapped to `503`/`502`), [ai/prompts.py](backend/portfolio/ai/prompts.py), [ai/generators.py](backend/portfolio/ai/generators.py) (validates against the section schema and retries once with the error; facts like name, email, social links, project links and image ids are always taken from `raw_input`, never from the model).
- Settings: `GEMINI_API_KEY`, `GEMINI_MODEL` (default `gemini-2.5-flash`) from `.env`; throttle rate `ai: 30/hour`. Without a key the AI endpoints return `503 "AI is not set up on the server: GEMINI_API_KEY is missing."`
- `default_theme()` now comes from the `minimal` preset (same values as before, no migration).
- Tests: [config/test_api.py](backend/portfolio/config/test_api.py) and [ai/tests.py](backend/portfolio/ai/tests.py), with Gemini mocked. All 36 backend tests pass.
- Not built: the optional public `/sites/{slug}/` (there's no "published" flag yet, so it would make every portfolio public).

### 16. Frontend: dashboard & editor (all `config` APIs)
- The frontend folder is now `frontend/portfolio_site/` (renamed from `portolio_site`).
- Routes: `/` **Dashboard**, `/portfolios/:id` **Editor** (`?tab=details|sections|theme|images` opens a tab). The placeholder Home page was removed.
- **Dashboard** ([pages/Dashboard.jsx](frontend/portfolio_site/src/pages/Dashboard.jsx)): list, create and delete portfolios. Each card has a small drawing of the site in its own theme colors and lifts on hover.
- **Editor** ([pages/Editor.jsx](frontend/portfolio_site/src/pages/Editor.jsx)): frosted top bar (rename, save status, Download ZIP), a left panel with sliding tabs, and a live preview on the right (phone / tablet / desktop widths animate).
  - **Details** ([DetailsPanel](frontend/portfolio_site/src/components/editor/DetailsPanel.jsx)): the 5-step form (basics, skills, experience, projects, contact). Each step autosaves its `raw_input` key 0.8 s after typing stops. The last step generates the site.
  - **Sections** ([SectionsPanel](frontend/portfolio_site/src/components/editor/SectionsPanel.jsx), [SectionCard](frontend/portfolio_site/src/components/editor/SectionCard.jsx)): generate or rewrite all, reorder, show/hide, add a custom section, delete. Each section has Edit (form), Ask AI (instruction plus quick chips) and History (restore) views, plus "Rewrite from my details".
  - **Theme** ([ThemePanel](frontend/portfolio_site/src/components/editor/ThemePanel.jsx)): 6 presets, light/dark mode, 5 colors (picker plus hex), heading and body fonts, and a warning when text contrast is under 4.5:1. Saved 0.5 s after the last change.
  - **Images** ([ImagesPanel](frontend/portfolio_site/src/components/editor/ImagesPanel.jsx)): drag-and-drop upload with description and type, plus a grid with delete. Images can then be picked in Details and section forms.
- One generic [FieldEditor](frontend/portfolio_site/src/components/editor/FieldEditor.jsx) builds every form from specs in [lib/fields.js](frontend/portfolio_site/src/lib/fields.js); [lib/themes.js](frontend/portfolio_site/src/lib/themes.js) mirrors the backend presets.
- `api()` from `useAuth()` sends the token and, on a 401, refreshes it once and retries (editing can last longer than the 30-minute access token). `request()` now supports `FormData`, text and blob responses.
- UI details: blur on the app bar, dialogs (native `<dialog>` with a blurred backdrop), toasts, and the "writing your sections" veil; hover lift on cards, sections and images; one short entrance animation per view; reduced-motion respected.
- Checked in the browser against the real backend with a temporary demo account (deleted afterwards): dashboard, all four editor tabs, and the live preview with an uploaded photo. `npm run lint` and `npm run build` pass.

### 17. Build sections without AI
- Why: the live preview only shows sections, and sections were only created by Gemini. With no valid `GEMINI_API_KEY`, the preview never showed the Details or the profile photo.
- New `POST /api/portfolios/{id}/build/` ([config/builder.py](backend/portfolio/config/builder.py)) fills hero, skills, experience, projects and contact from `raw_input` as typed:
  - **Hero:** name, role as the headline, "Based in {location}", About you as the bio, the photo, and buttons to #projects and #contact when those sections exist.
  - **Skills:** grouped by category ("Skills" if there's none). A level is kept only if it's beginner, intermediate, advanced or expert.
  - **Experience:** each line of "What you did" becomes a highlight (up to 6), with bullet markers removed.
  - **Projects:** title, notes, tech, live and repo links, and the screenshot.
  - **Contact:** email, social links and the call to action.
  - Parts with no details are skipped (returned in `skipped`). No AI key or rate limit needed.
- Generate and build share one save helper (`_upsert_sections` in [config/views.py](backend/portfolio/config/views.py)). New revision source `build` ("Built from details"), migration `config.0002_revision_source_build`.
- Frontend: a **Build without AI** button on the last Details step and in the empty Sections tab, plus **Rebuild from details** next to "Rewrite all". If AI generation fails (502/503), the error now suggests building without AI.
- 3 new tests (`BuildWithoutAITests`), all 39 backend tests pass. `npm run lint` and `npm run build` pass.

---

## Next steps (from plan.md)
- Add `GEMINI_API_KEY=...` to `backend/portfolio/.env` (from aistudio.google.com) to turn on generation.
- `ai` app endpoints: `POST /api/ai/bio/`, `POST /api/ai/project-description/` (then add "Write bio" / "Write description" buttons in the editor).

## Running locally

**Backend**
```bash
cd backend
myvenv\Scripts\activate
pip install -r requirements.txt
cd portfolio
python manage.py migrate
python manage.py runserver
```
Needs PostgreSQL running and `backend/portfolio/.env` with `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `POSTGRES_*`.

**Frontend**
```bash
cd frontend/portfolio_site
npm install
npm run dev
```
