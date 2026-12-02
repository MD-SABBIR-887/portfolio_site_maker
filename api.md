# API — app by app

Every REST endpoint the backend needs, grouped by Django app. Based on [plan.md](plan.md).

- Base URL: `/api/`
- Auth: `Authorization: Bearer <access_token>` (JWT) on every endpoint unless marked **public**
- Format: JSON, except image upload (`multipart/form-data`), preview (`text/html`) and export (`application/zip`)
- Ownership: a user can only see or change their own portfolios, sections and assets. Anything else returns `404`.

Status legend: ✅ exists · ⬜ to build · 💡 optional

| App | Prefix | Endpoints |
|---|---|---|
| `accounts` | `/api/auth/` | 4 |
| `config` | `/api/portfolios/`, `/api/sections/` | 21 |
| `ai` | `/api/ai/` | 2 |

---

## 1. `accounts` app

Code: [accounts/urls.py](backend/portfolio/accounts/urls.py). Logged-out requests are rate-limited to 20/min per client (`AnonRateThrottle`).

Login is SimpleJWT's stock `TokenObtainPairView`. Register only creates the account; the client then calls `auth/login/` with the same email and password to get tokens.

| Method | Path | Purpose | Status |
|---|---|---|---|
| POST | `auth/register/` | Create an account (**public**) | ✅ |
| POST | `auth/login/` | `TokenObtainPairView`: email + password → tokens (**public**) | ✅ |
| POST | `auth/token/refresh/` | Get a new access token (**public**) | ✅ |
| GET | `auth/me/` | Current user | ✅ |

`user` object: `{ "id": 1, "username": "jane", "email": "jane@example.com", "gender": "female", "date_joined": "..." }`
`gender`: `female` · `male` · `other` · `prefer_not_to_say`

**`POST auth/register/`**
```json
// request
{ "username": "jane", "email": "jane@example.com", "gender": "female", "password": "...", "password_confirm": "..." }
// 201: the user object
{ "id": 1, "username": "jane", "email": "jane@example.com", "gender": "female", "date_joined": "..." }
```
`400` with field errors if the email or username is already used (case-insensitive), the gender is missing/invalid, or the password fails Django's validators.

**`POST auth/login/`**
```json
// request
{ "email": "jane@example.com", "password": "..." }
// 200
{ "access": "...", "refresh": "..." }
```
Email matching is case-insensitive (custom `UserManager.get_by_natural_key`). `401 { "detail": "No active account found with the given credentials" }` on bad credentials. Call `auth/me/` with the access token to get the user.

**`POST auth/token/refresh/`** `{ "refresh": "..." }` → `{ "access": "..." }`
**`GET auth/me/`** → the `user` object

---

## 2. `config` app (portfolios)

Code: [config/views.py](backend/portfolio/config/views.py), routes in [config/urls.py](backend/portfolio/config/urls.py). Generation calls the Gemini service layer in [ai/](backend/portfolio/ai/). Tests: [config/test_api.py](backend/portfolio/config/test_api.py).

### Portfolios

| Method | Path | Purpose | Status |
|---|---|---|---|
| GET | `portfolios/` | List my portfolios | ✅ |
| POST | `portfolios/` | Create a portfolio (empty draft) | ✅ |
| GET | `portfolios/{id}/` | Portfolio detail, with its sections | ✅ |
| PATCH | `portfolios/{id}/` | Update `title`, `raw_input` (wizard autosave) or `theme` | ✅ |
| DELETE | `portfolios/{id}/` | Delete a portfolio and everything in it | ✅ |

**`POST portfolios/`**
```json
// request
{ "title": "Jane Doe — Portfolio" }
// 201
{ "id": 7, "title": "Jane Doe — Portfolio", "slug": "jane-doe-portfolio",
  "raw_input": {}, "theme": { "preset": "minimal", "...": "..." },
  "sections": [], "created_at": "...", "updated_at": "..." }
```

**`PATCH portfolios/{id}/`**: send only the fields you are changing.
```json
{ "raw_input": { "basics": { "name": "Jane" } } }
{ "theme": { "preset": "dark-pro", "colors": { "primary": "#22d3ee" } } }
```
`raw_input` and `theme` shapes are defined in [models.md](models.md).
- `raw_input` merges by top-level key (`basics`, `skills`, `experience`, `projects`, `contact`), so each wizard step can autosave just its own key.
- `theme` merges too (`colors` key by key). Changing `preset` resets colors, fonts and mode to that preset's defaults unless you send them in the same request. Presets: `minimal`, `dark-pro`, `gradient`, `classic-serif`, `neon`, `pastel`. Colors must be `#rrggbb`.
- `GET portfolios/` returns a light list (`id, title, slug, theme, created_at, updated_at`); detail includes `raw_input` and `sections`.

### Generation (uses the `ai` service layer)

| Method | Path | Purpose | Status |
|---|---|---|---|
| POST | `portfolios/{id}/generate/` | Generate all sections from `raw_input` with Gemini | ✅ |
| POST | `sections/{id}/regenerate/` | Regenerate one section from `raw_input` | ✅ |
| POST | `sections/{id}/edit-prompt/` | Edit a section with a natural-language instruction | ✅ |

**`POST portfolios/{id}/generate/`**
```json
// request (optional; defaults to all types)
{ "types": ["hero", "skills", "experience", "projects", "contact"] }
// 200
{ "sections": [ { "id": 31, "type": "hero", "order": 0, "visible": true, "content": { "...": "..." } } ] }
```
Replaces existing sections of those types and creates a `SectionRevision` (`source="generate"`) for each.

**`POST sections/{id}/edit-prompt/`**
```json
// request
{ "prompt": "make the bio more casual" }
// 200: updated section + the new revision id
{ "id": 31, "type": "hero", "content": { "...": "..." }, "revision_id": 88 }
```

These three are AI calls, so they are rate-limited (`UserRateThrottle`, about 30/hour) and can return the AI errors listed at the end of this file.

**`POST portfolios/{id}/build/`** ✅ (no AI)
```json
// request (optional; defaults to all types)
{ "types": ["hero", "skills", "experience", "projects", "contact"] }
// 200: types with no details are left out and listed in "skipped"
{ "sections": [ { "id": 31, "type": "hero", "...": "..." } ], "skipped": ["experience"] }
// 400 when the details have nothing to build (no name or role, no skills, jobs, projects or contact)
```
Fills sections straight from `raw_input`, exactly as typed ([config/builder.py](backend/portfolio/config/builder.py)): no Gemini key needed and no rate limit. Updates existing sections of those types like `generate/`, with revisions saved as `source="build"`.

### Sections

| Method | Path | Purpose | Status |
|---|---|---|---|
| GET | `portfolios/{id}/sections/` | List a portfolio's sections in order | ✅ |
| POST | `portfolios/{id}/sections/` | Add a section by hand (for example, `custom`) | ✅ |
| GET | `sections/{id}/` | Section detail | ✅ |
| PATCH | `sections/{id}/` | Manual edit of `content` or `visible` (creates a revision) | ✅ |
| DELETE | `sections/{id}/` | Remove a section | ✅ |
| POST | `portfolios/{id}/sections/reorder/` | Set the section order | ✅ |

**`PATCH sections/{id}/`**: `content` is validated against the schema for that section's `type`. If it doesn't match, the response is `400` with the validation error.
```json
{ "content": { "headline": "Full-stack developer", "...": "..." } }
{ "visible": false }
```

**`POST portfolios/{id}/sections/reorder/`**
```json
// request: section ids in their new order
{ "order": [31, 34, 32, 33, 35] }
// 200
{ "sections": [ { "id": 31, "order": 0 }, { "id": 34, "order": 1 }, "..." ] }
```

### Revisions

| Method | Path | Purpose | Status |
|---|---|---|---|
| GET | `sections/{id}/revisions/` | Revision history, newest first | ✅ |
| POST | `sections/{id}/revert/{rev_id}/` | Restore an old revision (saved as a new revision) | ✅ |

**`GET sections/{id}/revisions/`**
```json
[ { "id": 88, "source": "prompt_edit", "prompt": "make the bio more casual", "content": { }, "created_at": "..." } ]
```

### Assets (images)

| Method | Path | Purpose | Status |
|---|---|---|---|
| GET | `portfolios/{id}/assets/` | List uploaded images | ✅ |
| POST | `portfolios/{id}/assets/` | Upload an image (`multipart/form-data`) | ✅ |
| DELETE | `portfolios/{id}/assets/{asset_id}/` | Delete an image | ✅ |

**`POST portfolios/{id}/assets/`**: form fields `file` (required, image, max ~5 MB), `kind` (`avatar` / `project` / `other`), `alt_text`.
```json
// 201
{ "id": 12, "kind": "avatar", "url": "/media/assets/2026/11/jane.jpg", "alt_text": "Jane Doe" }
```

### Preview & export

| Method | Path | Purpose | Status |
|---|---|---|---|
| GET | `portfolios/{id}/preview/` | Full rendered site with CSS inlined (`text/html`), for the iframe | ✅ |
| GET | `portfolios/{id}/export/` | Download a `.zip` with `index.html`, `styles.css`, `assets/`, `README.txt` | ✅ |
| GET | `/sites/{slug}/` | Public hosted version of the site (**public**, outside `/api/`) | 💡 |

Both use the same `renderer.py`, so the preview always matches the download. Export responds with `Content-Disposition: attachment; filename="<slug>.zip"`.

---

## 3. `ai` app

Standalone writers. They return suggestions only and **don't save anything**: the frontend PATCHes the section after the user picks a result. Rate-limited like the generation endpoints.

| Method | Path | Purpose | Status |
|---|---|---|---|
| POST | `ai/bio/` | Write 2–3 bio variants for the hero section | ⬜ |
| POST | `ai/project-description/` | Write a description for one project | ⬜ |

**`POST ai/bio/`**
```json
// request
{ "facts": "5 yrs Python, built a fintech app, loves hiking", "tone": "friendly",
  "length": "medium", "person": "first" }
// 200
{ "variants": [ { "length": "short", "text": "..." }, { "length": "medium", "text": "..." }, { "length": "long", "text": "..." } ] }
```
`tone`: `professional` · `friendly` · `bold`. `person`: `first` · `third`.

**`POST ai/project-description/`**
```json
// request
{ "name": "Budget Buddy", "tech": ["React", "Django"], "notes": "tracks spending, charts", "link": "https://..." }
// 200
{ "summary": "One-line pitch.", "description": "2–3 sentence description." }
```

---

## Common error responses

| Code | When |
|---|---|
| `400` | Validation error (bad body, or section `content` that doesn't match its schema) |
| `401` | Missing or expired access token |
| `404` | Not found, or it belongs to another user |
| `429` | Rate limit hit on an AI endpoint |
| `502` | Gemini returned an error, an empty or blocked (safety) response, or JSON that still fails the schema after one retry |
| `503` | Gemini timed out or is overloaded after retries |

Error body: `{ "detail": "human-readable message" }`, plus field errors on `400`.

## Build order
1. `accounts`: register, then move token/me under `auth/`
2. Portfolio CRUD (+ `raw_input` autosave)
3. Section CRUD + reorder, then preview
4. Generate, regenerate, edit-prompt + revisions/revert
5. `ai/bio/`, `ai/project-description/`
6. Assets, then export
