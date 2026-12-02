# Models — app by app

All database models the backend needs, grouped by Django app. Based on [plan.md](plan.md).

Status legend: ✅ exists · ⬜ to build · 💡 optional

| App | Models | Status |
|---|---|---|
| `accounts` | `User` (custom, email login + gender) | ✅ |
| `config` | `Portfolio`, `Section`, `SectionRevision`, `Asset` | ✅ |
| `ai` | — (no required models) · `AIRequestLog` | 💡 |

Every model below also gets the usual `id` (auto primary key).

---

## 1. `accounts` app

### `User` — custom `accounts.User(AbstractUser)` ✅
`AUTH_USER_MODEL = 'accounts.User'`. Users log in with **email** (`USERNAME_FIELD = 'email'`, `REQUIRED_FIELDS = ['username']`).

| Field | Type | Notes |
|---|---|---|
| `email` | EmailField, unique | login field; saved lowercase |
| `username` | CharField(150), unique | display name |
| `gender` | CharField(20, choices) | `female`, `male`, `other`, `prefer_not_to_say`; `blank=True` on the model (so `createsuperuser` works) but required by the register API |
| `password` | hashed | set via `set_password()` |
| `first_name`, `last_name` | CharField | optional |
| `date_joined`, `last_login`, `is_active`, `is_staff` | built-in | — |

Other apps should point at it with `settings.AUTH_USER_MODEL`, not `auth.User`.

---

## 2. `config` app (portfolios)

Code: [config/models.py](backend/portfolio/config/models.py), section schemas in [config/schemas.py](backend/portfolio/config/schemas.py). `Section.clean()` validates `content` against its schema; `section.snapshot(source, prompt=None)` saves a `SectionRevision`.

### `Portfolio` ✅
One portfolio site per row. A user can have many.

| Field | Type | Notes |
|---|---|---|
| `owner` | ForeignKey(`User`, `on_delete=CASCADE`, `related_name="portfolios"`) | all queries filtered by owner |
| `title` | CharField(200) | e.g. "Jane Doe — Portfolio" |
| `slug` | SlugField(220), unique | auto from title; used for `/sites/{slug}/` (stretch goal) |
| `raw_input` | JSONField(default=dict) | everything from the wizard (see shape below) |
| `theme` | JSONField(default=default_theme) | preset + colors + fonts + mode (see shape below) |
| `created_at` | DateTimeField(auto_now_add) | |
| `updated_at` | DateTimeField(auto_now) | |

`Meta`: `ordering = ["-updated_at"]`

**`raw_input` shape** (validated in the serializer):
```json
{
  "basics":     { "name": "", "role": "", "location": "", "notes": "", "tone": "professional|friendly|bold", "avatar_asset_id": null },
  "skills":     [ { "name": "React", "level": "advanced", "category": "Frontend" } ],
  "experience": [ { "company": "", "role": "", "start": "", "end": "", "location": "", "notes": "" } ],
  "projects":   [ { "name": "", "tech": [], "link": "", "repo": "", "notes": "", "image_asset_id": null } ],
  "contact":    { "email": "", "socials": [ { "platform": "github", "url": "" } ], "cta_text": "" }
}
```

**`theme` shape:**
```json
{
  "preset": "minimal",
  "colors": { "primary": "#2563eb", "secondary": "#64748b", "background": "#ffffff", "text": "#0f172a", "accent": "#f59e0b" },
  "font_heading": "Inter",
  "font_body": "Inter",
  "mode": "light"
}
```

---

### `Section` ✅
One block of the site (hero, skills, …). Content is **structured JSON**, never raw HTML.

| Field | Type | Notes |
|---|---|---|
| `portfolio` | ForeignKey(`Portfolio`, `on_delete=CASCADE`, `related_name="sections"`) | |
| `type` | CharField(20, `choices=SectionType`) | `hero`, `skills`, `experience`, `projects`, `contact`, `custom` |
| `order` | PositiveIntegerField(default=0) | position on the page |
| `visible` | BooleanField(default=True) | hidden sections are not rendered |
| `content` | JSONField(default=dict) | validated against `config/schemas.py` for its `type` |
| `created_at` | DateTimeField(auto_now_add) | |
| `updated_at` | DateTimeField(auto_now) | |

`Meta`: `ordering = ["order"]`; index on `(portfolio, order)`.
Validation: `clean()` / serializer runs `jsonschema.validate(content, SCHEMAS[type])`.

**`content` schema per type** (defined in `schemas.py`):

| `type` | `content` shape |
|---|---|
| `hero` | `{name, headline, tagline, bio, cta_primary{label, href}, cta_secondary{label, href}, avatar_asset_id}` |
| `skills` | `{groups: [{category, items: [{name, level?}]}], summary?}` |
| `experience` | `{items: [{company, role, start, end, location, highlights: [string]}]}` |
| `projects` | `{items: [{title, summary, description, tech: [string], links{live, repo}, image_asset_id, featured}]}` |
| `contact` | `{heading, message, email, socials: [{platform, url}], cta_label, form_action?}` |
| `custom` | `{heading, body}` |

---

### `SectionRevision` ✅
A snapshot of a section's content every time it changes, for history and undo.

| Field | Type | Notes |
|---|---|---|
| `section` | ForeignKey(`Section`, `on_delete=CASCADE`, `related_name="revisions"`) | |
| `content` | JSONField | full copy of `Section.content` at that point |
| `prompt` | TextField(null=True, blank=True) | the natural-language instruction that caused it; `null` for manual edits |
| `source` | CharField(20, choices) | `generate`, `regenerate`, `prompt_edit`, `manual`, `revert` |
| `created_at` | DateTimeField(auto_now_add) | |

`Meta`: `ordering = ["-created_at"]`

---

### `Asset` ✅
An uploaded image (avatar or project screenshot). Used in the preview and copied into the export zip.

| Field | Type | Notes |
|---|---|---|
| `portfolio` | ForeignKey(`Portfolio`, `on_delete=CASCADE`, `related_name="assets"`) | |
| `file` | ImageField(`upload_to="assets/%Y/%m/"`) | needs Pillow ✅ (installed) and `MEDIA_ROOT` / `MEDIA_URL` |
| `kind` | CharField(20, choices) | `avatar`, `project`, `other` |
| `alt_text` | CharField(200, blank=True) | used in the rendered `<img alt>` |
| `created_at` | DateTimeField(auto_now_add) | |

Section content refers to assets by id (`avatar_asset_id`, `image_asset_id`).

---

## 3. `ai` app

The `ai` app is a service layer (`client.py`, `prompts.py`, `generators.py`, `views.py`) and **needs no models** to work.

### `AIRequestLog` 💡 optional
Useful for tracking Gemini usage and cost, and for debugging bad outputs.

| Field | Type | Notes |
|---|---|---|
| `user` | ForeignKey(`User`, `on_delete=SET_NULL`, null=True) | |
| `task` | CharField(30) | `generate_section`, `bio`, `project_description`, `edit_section` |
| `model` | CharField(60) | value of `GEMINI_MODEL` at call time |
| `input_tokens` | PositiveIntegerField(null=True) | from `resp.usage_metadata` |
| `output_tokens` | PositiveIntegerField(null=True) | |
| `latency_ms` | PositiveIntegerField | |
| `success` | BooleanField | |
| `error` | TextField(blank=True) | error code/message on failure |
| `created_at` | DateTimeField(auto_now_add) | |

---

## Relationships

```
User 1 ──< Portfolio 1 ──< Section 1 ──< SectionRevision
                      └──< Asset
User 1 ──< AIRequestLog   (optional)
```

## Build order
1. `portfolios`: `Portfolio` + `Section` → `makemigrations` → `migrate`
2. `SectionRevision`
3. `Asset` (after setting `MEDIA_ROOT` / `MEDIA_URL`)
4. `AIRequestLog` (only if wanted)
5. Register all of them in each app's `admin.py`
