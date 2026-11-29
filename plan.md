# Portfolio Site Maker — Build Plan (Django backend + React frontend, Gemini AI)

## Context
Build a platform where a user fills in a form about themselves (bio, skills, experience, projects, contacts), **Google Gemini** writes/polishes the copy for each section, the user picks a theme and colors, sees a live preview, edits sections with natural-language prompts ("make the bio more casual"), and downloads a clean static HTML/CSS site. The project has two top-level folders: `backend/` (Django project `config`, virtualenv in `backend/venv/`) and `frontend/portfolio_site_maker/` (Vite + React app).

**Change from previous plan:** the AI provider is now Gemini (Google Gen AI SDK) instead of Claude. Everything else (architecture, data model, phases) is unchanged; the AI layer is isolated in `backend/ai/` so the swap only touches that app, settings/env, tests, and deployment secrets.

**Core design decision:** each section is stored as **structured JSON content** (not raw HTML). Gemini returns JSON that matches a per-section schema (via Gemini's structured output: `response_mime_type="application/json"` + a response schema); the backend renders that JSON into HTML/CSS with **Django templates**. The same renderer powers both the live preview and the export, so what you see is exactly what you download, and AI edits can never break the page markup.

---

## Tech stack
| Layer | Choice |
|---|---|
| Backend | Django 5 + Django REST Framework, `djangorestframework-simplejwt` (auth), `django-cors-headers`, **`google-genai` Python SDK** (`from google import genai`), `jsonschema`, `python-dotenv`, SQLite (dev) → PostgreSQL (prod), `pytest-django` |
| Frontend | Vite + React (TypeScript), React Router, TanStack Query (API calls/caching), react-hook-form + zod (forms), Tailwind CSS (app UI only), `@dnd-kit` (section reordering), axios |
| AI | Gemini via the Google Gen AI SDK, API key from Google AI Studio. Model id in settings (`GEMINI_MODEL`, default a current Flash model e.g. `gemini-2.5-flash` — fast/cheap; switch to a Pro model for higher quality). Structured JSON output via `response_json_schema` |
| Testing | pytest (backend, Gemini client mocked), Vitest + React Testing Library, Playwright (Chromium/Firefox/WebKit + mobile viewports) |
| Deploy | Backend: Render/Railway (gunicorn + whitenoise + Postgres). Frontend: Vercel/Netlify (static Vite build) |

---

## Folder structure
```
Portfolio Site Maker/
├── backend/
│   ├── venv/                       # Python virtualenv (git-ignored)
│   ├── manage.py
│   ├── requirements.txt
│   ├── .env.example                # GEMINI_API_KEY, GEMINI_MODEL, SECRET_KEY, DATABASE_URL, CORS_ORIGINS
│   ├── config/                     # settings.py, urls.py, wsgi.py, asgi.py
│   ├── accounts/                   # register/login (JWT)
│   ├── portfolios/
│   │   ├── models.py               # Portfolio, Section, SectionRevision, Asset
│   │   ├── serializers.py
│   │   ├── views.py                # CRUD, preview, export, reorder
│   │   ├── schemas.py              # JSON schema per section type (hero, skills, experience, projects, contact)
│   │   ├── themes.py               # theme presets → CSS variables
│   │   ├── renderer.py             # section JSON + theme → HTML string / CSS string
│   │   ├── exporter.py             # zip builder
│   │   └── templates/site/         # base.html, sections/hero.html, skills.html, experience.html, projects.html, contact.html, styles.css
│   └── ai/
│       ├── client.py               # single Gemini client wrapper (generate_json(), retries, timeouts, error mapping)
│       ├── prompts.py              # system instructions per task
│       ├── generators.py           # generate_section(), write_bio(), describe_project(), edit_section()
│       └── views.py                # /api/ai/* endpoints
└── frontend/
    └── portfolio_site_maker/
        ├── package.json, vite.config.ts, index.html, .env.example (VITE_API_URL)
        ├── public/
        └── src/
            ├── api/                    # axios instance + typed endpoint functions
            ├── types/                  # Portfolio, Section, Theme types (mirror backend schemas)
            ├── pages/                  # Login, Dashboard, Wizard, Editor
            ├── components/
            │   ├── wizard/             # StepBasics, StepSkills, StepExperience, StepProjects, StepContact
            │   ├── editor/             # SectionList (drag/reorder), SectionEditor, PromptEditBox, RevisionHistory
            │   ├── theme/              # ThemePicker, ColorPicker, FontPicker
            │   └── preview/            # LivePreview (iframe), DeviceToggle
            └── hooks/                  # usePortfolio, usePreview (debounced), useAiAction
```

---

## Data model (backend/portfolios/models.py)
- **Portfolio**: `owner` (FK User), `title`, `slug`, `raw_input` (JSON — everything from the form), `theme` (JSON: `preset`, `colors{primary,secondary,background,text,accent}`, `font_heading`, `font_body`, `mode` light/dark), timestamps.
- **Section**: `portfolio` (FK), `type` (hero | skills | experience | projects | contact | custom), `order`, `visible`, `content` (JSON validated against `schemas.py`), timestamps.
- **SectionRevision**: `section` (FK), `content` snapshot, `prompt` that caused it (nullable), `created_at` — enables undo/history for prompt edits.
- **Asset**: `portfolio` (FK), `file` (ImageField — avatar, project screenshots), used in render and copied into export zip.

## API (DRF, all under `/api/`)
| Method & path | Purpose |
|---|---|
| `POST auth/register`, `auth/token`, `auth/token/refresh` | JWT auth |
| `GET/POST portfolios/`, `GET/PATCH/DELETE portfolios/{id}/` | Portfolio CRUD (PATCH used for theme changes) |
| `POST portfolios/{id}/generate/` | Generate all sections from `raw_input` with Gemini |
| `GET/PATCH sections/{id}/`, `POST portfolios/{id}/sections/reorder/` | Manual edits & ordering |
| `POST sections/{id}/regenerate/` | Regenerate one section from raw input |
| `POST sections/{id}/edit-prompt/` `{prompt}` | AI edit via natural language → new revision |
| `POST sections/{id}/revert/{rev_id}/` | Undo to a revision |
| `POST ai/bio/` `{facts, tone, length}` | Standalone bio writer (returns 2–3 variants) |
| `POST ai/project-description/` `{name, tech, notes, link}` | Project description writer |
| `GET portfolios/{id}/preview/` | Full rendered HTML (inline CSS) for iframe |
| `GET portfolios/{id}/export/` | Download `.zip` (index.html, styles.css, assets/) |
| `POST/DELETE portfolios/{id}/assets/` | Image upload |

---

## Phased implementation (maps to your 13 milestones)

### Phase 0 — Project setup
- `backend/`: venv, `django-admin startproject config .`, apps `accounts`, `portfolios`, `ai`; DRF, CORS, JWT, `.env` loading; `GEMINI_API_KEY` read from env only (never sent to frontend). Get the key from Google AI Studio (aistudio.google.com → "Get API key").
- `pip install google-genai jsonschema` (plus the other backend deps).
- `frontend/portfolio_site_maker/`: `cd frontend && npm create vite@latest portfolio_site_maker -- --template react-ts`, install deps, Tailwind, axios instance with JWT interceptor + refresh, React Router layout.
- Root `README.md` with run instructions; `.gitignore` for both; `git init`.

### 1. User input form for portfolio data
- Multi-step **Wizard** (react-hook-form + zod per step): Basics (name, role, location, avatar upload, short raw notes about yourself, desired tone), Skills (tag input + proficiency/category), Experience (repeatable entries: company, role, dates, bullet notes), Projects (repeatable: name, tech, link, repo, rough notes, screenshot), Contact (email, socials, CTA text).
- Autosave draft into `Portfolio.raw_input` via PATCH (debounced) so nothing is lost on refresh.
- Backend serializer validates `raw_input` shape.

### 2. Dynamic section generator with Gemini
- `ai/client.py`: one module-level `genai.Client(api_key=settings.GEMINI_API_KEY)` and a helper:
  ```python
  def generate_json(system: str, user: str, schema: dict, temperature=0.7) -> dict:
      resp = client.models.generate_content(
          model=settings.GEMINI_MODEL,
          contents=user,
          config=types.GenerateContentConfig(
              system_instruction=system,
              response_mime_type="application/json",
              response_json_schema=schema,
              temperature=temperature,
              max_output_tokens=4096,
              http_options=types.HttpOptions(timeout=60_000),
          ),
      )
      return json.loads(resp.text)
  ```
  Retry with backoff on 429 / 5xx (`google.genai.errors.ServerError`, `ClientError` with code 429); map other `APIError`s to clean DRF 502/503 responses. Also handle empty/blocked responses (`resp.text` is None or `finish_reason` = SAFETY) → 502 with a friendly message.
- **Schema note:** keep `schemas.py` to the JSON Schema subset Gemini supports well (`type`, `properties`, `required`, `items`, `enum`, `description`, `maxItems`); avoid `$ref`, `oneOf`, `patternProperties`. Same schema is used for Gemini output and for `jsonschema` validation.
- `ai/generators.py::generate_section(type, raw_input, theme_tone)`: system instruction from `prompts.py` + the section's schema from `portfolios/schemas.py` → `generate_json()` → validate with `jsonschema` before saving; on failure retry once (feeding back the validation error).
- `POST portfolios/{id}/generate/` loops through enabled section types, creates `Section` rows + initial `SectionRevision`. Run sections concurrently with a thread pool (or `client.aio` async) to cut latency.
- Frontend: "Generate my site" button → loading state per section → redirect to Editor.

### 3. Hero section with AI-powered bio writer
- Hero schema: `{name, headline, tagline, bio, cta_primary{label,href}, cta_secondary, avatar_asset_id}`.
- `POST ai/bio/` returns 2–3 bio variants (short / medium / long, chosen tone: professional, friendly, bold) — one Gemini call with schema `{variants: [{length, text}]}`. UI shows variant cards; picking one PATCHes the hero section.
- Prompt rules: only use facts the user provided (no invented employers/awards), first vs third person option, word-count limits.

### 4. Skills & experience section
- Skills schema: `{groups: [{category, items: [{name, level?}]}], summary?}` — Gemini groups/normalizes raw tags (e.g. "react, React.js" → "React") into categories.
- Experience schema: `{items: [{company, role, start, end, location, highlights: [string]}]}` — Gemini rewrites rough notes into concise, action-verb bullets; dates kept verbatim from input.
- Templates: skills as chips/grid, experience as a timeline.

### 5. Projects showcase with AI descriptions
- Projects schema: `{items: [{title, summary, description, tech: [], links{live, repo}, image_asset_id, featured}]}`.
- `POST ai/project-description/` per project ("✨ Write description" button next to each project) + bulk generation in Phase 2.
- Template: responsive card grid, featured project spans wider.

### 6. Contact section generator
- Contact schema: `{heading, message, email, socials: [{platform, url}], cta_label}`.
- Gemini writes heading + inviting message; social links come only from user input (validated URLs, overwritten server-side from `raw_input` after generation). Output is a `mailto:` link + social icons (inline SVG — no external icon dependency in export). Optional: Formspree-compatible form action field the user can paste.

### 7. Theme & color customization
- `themes.py`: 4–6 presets (Minimal, Dark Pro, Gradient, Classic Serif, Neon, Pastel), each = set of CSS variables + layout flags.
- All section templates use only CSS custom properties (`--color-primary`, `--font-heading`, `--radius`, `--spacing`…), so theming = swapping a `:root{}` block.
- Frontend `ThemePicker` (preset cards), `ColorPicker` (react-colorful) for each color, Google Font selector, light/dark toggle; changes PATCH `portfolio.theme` (debounced). Show a WCAG contrast warning when text/background contrast < 4.5.

### 8. Clean HTML & CSS output
- `renderer.py::render_site(portfolio, mode)` → renders `templates/site/base.html` with visible sections in order; `mode="preview"` inlines CSS, `mode="export"` links `styles.css`.
- Rules for "clean" output: semantic HTML5 (`header/nav/main/section/footer`), no framework/JS dependency, mobile-first CSS with grid/flex, `meta viewport`, OG/SEO meta tags from hero, alt text on images, HTML autoescaped (Django default — protects against injected markup from AI or user input).
- Optional polish: prettify output with `BeautifulSoup.prettify` or a minify toggle.

### 9. Live preview
- `LivePreview` component: `<iframe srcDoc={html} sandbox>` fed by `GET preview/` via TanStack Query; refetch on any section/theme mutation (invalidate query key), debounced ~400 ms.
- Device toggle (mobile 375 / tablet 768 / desktop 1280) by resizing the iframe width.
- Editor layout: left = section list + editors, right = live preview. Click a section in preview → scroll to its editor (postMessage with `data-section-id`).

### 10. Export & download
- `exporter.py`: build zip in memory (`zipfile` + `BytesIO`): `index.html`, `styles.css`, `assets/*` (images rewritten to relative paths), `README.txt` (how to host on GitHub Pages/Netlify). Return as `FileResponse` with `Content-Disposition: attachment`.
- Frontend: "Download ZIP" button (blob download) + "Copy HTML" button.
- Stretch: "Publish" to a hosted URL (`/sites/{slug}/`) served by Django.

### 11. Editing & iterating sections via prompt
- `PromptEditBox` under each section: free-text instruction + quick chips ("shorter", "more formal", "add metrics", "fix grammar").
- `edit_section(section, prompt)`: sends current section JSON + raw_input facts + instruction; Gemini returns the full updated JSON via the same response schema (lower temperature, ~0.4, for faithful edits) → validated → saved as new `SectionRevision` with the prompt.
- `RevisionHistory` drawer: list revisions, preview diff, one-click revert. Manual field editing (inline form) also creates revisions.
- Basic rate limiting on AI endpoints (DRF `UserRateThrottle`, e.g. 30/hour) to stay within Gemini free-tier / paid quotas and control cost.

### 12. Cross-browser & responsiveness testing
- Backend: pytest for models, schema validation, renderer output (snapshot), exporter zip contents, AI endpoints with `ai.client.generate_json` **mocked** (monkeypatch — no real Gemini calls in tests). One optional `@pytest.mark.live` smoke test that hits Gemini when `GEMINI_API_KEY` is set, to check each schema is accepted.
- Frontend: Vitest + RTL for wizard validation, theme picker, prompt edit flow (API mocked with MSW).
- Playwright E2E: projects for Chromium, Firefox, WebKit + `iPhone 13`, `Pixel 7`, iPad viewports — run full flow (register → wizard → generate (mocked AI) → theme change → prompt edit → export) and screenshot the exported `index.html` at each viewport.
- Manual checks: Lighthouse (performance/accessibility ≥ 90 on exported site), W3C HTML validator on export.

### 13. Final walkthrough & deployment
- Backend: `gunicorn`, `whitenoise` for static, `dj-database-url` + Postgres, `DEBUG=False`, `ALLOWED_HOSTS`/`CORS_ALLOWED_ORIGINS`/`CSRF_TRUSTED_ORIGINS` from env, media storage on S3/Cloudinary (uploads), `GEMINI_API_KEY` + `GEMINI_MODEL` as host secrets. Deploy to Render/Railway.
- Frontend: `npm run build`, deploy to Vercel/Netlify with `VITE_API_URL` pointing to the backend; SPA rewrite rule.
- Optional: GitHub Actions CI running pytest, Vitest and Playwright on push.
- Walkthrough script: create account → fill wizard → generate → swap bio variant → regenerate a project description → change theme/colors → prompt-edit contact section → check mobile preview → download ZIP → open locally.

---

## Suggested build order (so something works end-to-end early)
1. Phase 0 setup + auth + Portfolio/Section models
2. Wizard form saving `raw_input` (no AI yet)
3. Renderer + templates with hard-coded sample JSON + live preview iframe
4. Gemini client (`generate_json`) + generate all sections
5. Bio writer, project descriptions, prompt edits + revisions
6. Themes/colors
7. Export ZIP
8. Tests → deployment

## Verification
- Quick Gemini check first: `python -c "from ai.client import generate_json; ..."` (or a `manage.py ai_smoke` command) generating a hero section from sample input and validating it against the schema.
- `cd backend && python manage.py migrate && python manage.py runserver` ; `cd frontend/portfolio_site_maker && npm run dev` — complete the walkthrough above in the browser.
- `pytest` (backend), `npm run test` (Vitest), `npx playwright test` (E2E across 3 engines + mobile viewports).
- Unzip an export, open `index.html` directly from disk with no server and confirm it renders identically to the live preview with no console errors and no external JS.
