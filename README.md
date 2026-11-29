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
│       └── portfolio/          # settings.py, urls.py, wsgi.py, asgi.py
└── frontend/
    └── portolio_site/          # Vite + React app
        └── src/                # api.js, auth/, components/, pages/ (Login, Register, Home)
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
- Created the Vite + React (JavaScript) app in [frontend/portolio_site/](frontend/portolio_site/) with ESLint; dependencies installed.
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
- [src/api.js](frontend/portolio_site/src/api.js): fetch wrapper (base URL from `VITE_API_URL`, default `http://localhost:8000/api`; see [.env.example](frontend/portolio_site/.env.example)) that maps DRF errors to field messages.
- [src/auth/](frontend/portolio_site/src/auth/): `AuthProvider` keeps tokens + user in `localStorage`, checks the token on load and refreshes it when it has expired.
- Design uses terracotta `#C4522D`, olive `#6B7C3D` and sand `#F2D7B6` with the Bricolage Grotesque font. It's a split layout: on the olive side, a "paper cut-out" mock portfolio (hero / skills / projects) that updates live with the username and gender typed on the register page; on the sand side, the form. It has gender pill buttons, a show/hide password toggle, inline field errors, a single page-load animation (turned off for reduced-motion users), and a single-column mobile layout.
- Removed the Vite starter `App.css` and starter markup; `npm run lint` and `npm run build` pass.

### 12. Login & register use SimpleJWT's `TokenObtainPairView`
- `POST /api/auth/login/` is now SimpleJWT's stock `TokenObtainPairView` (no custom serializer): `{email, password}` → `{access, refresh}`. The custom `LoginSerializer` and `RefreshView` wrapper were removed, and `token/refresh/` uses the stock `TokenRefreshView`.
- `POST /api/auth/register/` now only creates the account and returns the user (`201`). Tokens come from the login endpoint.
- Added a custom `UserManager` whose `get_by_natural_key` matches email case-insensitively, so the stock view still accepts `Jane@Example.com` (migration `accounts.0002_alter_user_managers`).
- Rate limit is now DRF's `AnonRateThrottle` (`20/min` for logged-out requests), since the stock view has no `throttle_scope`.
- Frontend [AuthProvider](frontend/portolio_site/src/auth/AuthProvider.jsx): login gets the tokens, then loads the user from `/auth/me/`. Register creates the account, then logs in the same way. A `401` from login still shows "Email or password is incorrect."
- Tests updated (9, all passing), including register followed by getting tokens.

---

## Next steps (from plan.md)
- Create apps `portfolios`, `ai`.
- Portfolio / Section / SectionRevision / Asset models + migrations.
- Frontend: wizard form after sign-up.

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
cd frontend/portolio_site
npm install
npm run dev
```
