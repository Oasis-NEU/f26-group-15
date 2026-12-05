# LabelAI

A prototype tool for labeling images. Upload images, draw boxes and polygons, ask a YOLO model for suggestions, accept or reject them, and export the result as a training dataset (COCO, YOLO, or JSON).

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite (`frontend/`) |
| Backend | Python, FastAPI, SQLAlchemy (`backend/`) |
| Database | Supabase Postgres (SQLite or plain Postgres also work; change `DATABASE_URL`) |
| Image files | Supabase Storage, private bucket, signed URLs |
| Model | Ultralytics YOLOE (`yoloe-11s-seg.pt`), open-vocabulary: it detects whatever text you give it |
| Auth | Supabase Auth; the backend verifies the JWT on every request |

## How it fits together

```
Browser (React)  ──HTTP + Bearer token──▶  FastAPI  ──SQLAlchemy──▶  Postgres / SQLite
      │                                       │
      └── sign in ──▶ Supabase Auth           ├── supabase-py ──▶  Supabase Storage (image files)
                                              └── detector.py ──▶  YOLO (runs in the API process)
```

- The frontend signs users in with Supabase and sends the access token on every request.
- The backend checks the token against Supabase's public keys (JWKS), so it never sees passwords.
- Images go to Storage. The database stores only the path, and the API returns a signed URL that lasts one hour.
- `POST /images/{id}/predict` runs YOLOE and returns suggestions without saving them. It looks for the typed prompt, or the class name when there is no prompt. The frontend saves them only after the user accepts them.

## Prerequisites

- Python 3.11 or newer
- Node.js 20 or newer
- A Supabase project. You can skip it for a local SQLite and mock-UI setup; see [Running without Supabase](#running-without-supabase).

## Setup

### 1. Supabase

1. Create a project at [supabase.com](https://supabase.com).
2. In **Storage**, create a **private** bucket named `images`.
3. In **Authentication → Sign In / Providers**, enable **Email**. For local testing, turn off **Confirm email**.
4. In **Authentication → URL Configuration**, set the Site URL to `http://localhost:5173`.
5. In **Project Settings → JWT Keys**, check that the current signing key is **ECC** or **RSA**, not legacy HS256.
6. Collect these values:
   - **Project URL**, used by both the frontend and the backend.
   - **Publishable key** (`sb_publishable_…`), used only by the frontend.
   - **Secret key** (`sb_secret_…`), used only by the backend. Never put it in frontend code.
   - **Database connection string**: click **Connect**, choose **Session pooler**, and change the prefix to `postgresql+psycopg://`.

### 2. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then fill in the values
```

`backend/.env`:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | `postgresql+psycopg://postgres.<ref>:<password>@<region>.pooler.supabase.com:5432/postgres`. If unset, the backend uses a local `labelai.db` (SQLite). |
| `FRONTEND_ORIGIN` | The origin allowed by CORS. Default: `http://localhost:5173`. |
| `SUPABASE_URL` | Project URL. Used for Storage and to verify login tokens. |
| `SUPABASE_SECRET_KEY` | Secret key for Storage uploads and downloads. |

Run the backend:

```bash
uvicorn main:app --reload --port 8000
```

- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

Tables are created automatically on startup. After they are first created, enable **Row Level Security** on each table in the Supabase Table Editor. The backend connects as the database owner and is not affected, but RLS stops anyone from reading the tables directly with the publishable key.

The first predict request downloads `yoloe-11s-seg.pt` and its MobileCLIP text encoder if they are not already present.

Each project belongs to the user who created it (`projects.owner_id`). If your `projects` table was created before that column existed, add it in the Supabase SQL Editor (or delete `labelai.db` when using SQLite):

```sql
alter table projects add column owner_id varchar(36);
create index ix_projects_owner_id on projects (owner_id);
-- optional: give existing projects to your account (Authentication → Users → your user's UID)
update projects set owner_id = '<your-user-id>' where owner_id is null;
```

### 3. Frontend

```bash
cd frontend
npm install
cp .env.example .env.local    # then fill in the values
npm run dev                   # http://localhost:5173
```

`frontend/.env.local`:

| Variable | Value |
|---|---|
| `VITE_API_MODE` | `http` to use the backend, or `mock` for the in-browser demo backend |
| `VITE_API_URL` | `http://localhost:8000` |
| `VITE_PUBLIC_SUPABASE_URL` | Project URL |
| `VITE_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Publishable key |

Restart `npm run dev` after changing any env file.

### Running without Supabase

- **UI only:** set `VITE_API_MODE=mock` and leave the Supabase values blank. The app runs entirely in the browser with demo data, with no backend and no login.
- **Backend on SQLite:** leave `DATABASE_URL` unset. Image upload and auth still need `SUPABASE_URL` and the secret key.

## Using the app

1. Sign up and sign in.
2. Create a project, then add label classes (name and color).
3. Create a dataset and upload images (PNG or JPEG).
4. Open an image and draw boxes or polygons. Changes save automatically.
5. Choose a class and ask the model for suggestions, optionally with a prompt such as `nucleus`. With no prompt, the class name is used. Suggestions appear as pending. Accept or reject each one.
6. On the dataset page, export as **COCO JSON**, **YOLO** (one `.txt` bundle with `### classes.txt` and `### labels/<image>.txt` sections), or **LabelAI JSON**.

Only **accepted** annotations are exported. Pending AI suggestions are skipped.

Sample images for testing are in [`test_images/`](test_images/).

## API

The full list of routes is in [`docs/api-contract.md`](docs/api-contract.md), and every request and response shape is in [`docs/schema.md`](docs/schema.md). Summary:

| Resource | Routes |
|---|---|
| Projects | `GET/POST /projects`, `GET/DELETE /projects/{id}` |
| Classes | `GET/POST /projects/{id}/classes`, `PATCH/DELETE /classes/{id}` |
| Datasets | `GET/POST /projects/{id}/datasets`, `GET/DELETE /datasets/{id}` |
| Images | `GET/POST /datasets/{id}/images`, `GET/PATCH/DELETE /images/{id}` |
| Annotations | `GET/PUT /images/{id}/annotations` (PUT replaces all of them) |
| Predict | `POST /images/{id}/predict` |
| Export | `GET /datasets/{id}/export?format=coco\|yolo\|json` |

Every route except `/health` needs `Authorization: Bearer <Supabase access token>` and returns `401` without a valid token. To try routes in `/docs`, click **Authorize** and paste the `access_token` from the browser. Find it in DevTools → Application → Local Storage → `sb-<ref>-auth-token`.

## Project structure

```
backend/
  main.py          app, CORS, routers
  config.py        reads .env
  database.py      engine and session; the only file that knows which database is in use
  models.py        SQLAlchemy tables
  schemas.py       Pydantic request and response shapes (match docs/schema.md)
  auth.py          verifies Supabase JWTs
  storage.py       Supabase Storage: save, signed URL, read, delete
  detector.py      all YOLOE code; no other file imports ultralytics
  exporters.py     COCO and YOLO format conversion
  routers/         projects, classes, datasets, images, annotations, predict, export
frontend/          React app (see frontend/README.md and docs/frontend-structure.md)
docs/              API contract, JSON schema, frontend guide
test_images/       sample images
```

## Tests

Frontend, from `frontend/`:

```bash
npm test            # unit tests
npm run typecheck
npm run lint
```

The backend has no automated tests yet. Test it with `/docs` and the frontend.

## Known limitations

- Deleting a project or dataset removes its database rows but leaves its image files in Storage. Deleting a single image removes both.
- Every suggestion gets the class chosen in the UI. Each request looks for one thing.
- YOLOE is a general-purpose model. It can look for any word, but it was not trained on medical images, so expect weak results on microscopy until a custom-trained `.pt` replaces it in `detector.py`.
- The backend returns boxes only. The mock backend returns polygons. YOLOE-seg also produces masks, so polygons could be added later from `result.masks.xy`.
- One prediction runs at a time, because a lock guards the shared model.
- "Find more like this" example boxes are accepted by the API but ignored; only the text prompt or class name is used.
- The YOLO export is a single text bundle, not a zip of files.
- Mask annotations are accepted by the API but not exported. The UI has no mask tool.
- Schema changes need the affected tables dropped and recreated, because there are no migrations (Alembic) yet.

## Security notes

- Never commit `.env` or `.env.local`. Both are in `.gitignore`.
- The secret key and database password belong only in `backend/.env`.
- The publishable key is safe in the browser only while RLS is enabled on every table.
