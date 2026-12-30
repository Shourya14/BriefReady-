# BriefReady (Base Skeleton)

Turn a vague client request into a brief you can trust.
Built by **Team DEV-X** (MeetAndHack).

> This repository is the **base skeleton** so all four team members can work in parallel. Screens currently use sample data from `API.md`, and feature endpoints return `501 Not Implemented` stubs until each owner builds their part.

## Folder Ownership

| Member | Folders |
| --- | --- |
| **Om** | `backend/ai/`, `backend/briefs/` |
| **Shourya** | `frontend/workspace/`, `frontend/profile/`, `backend/profiles/` |
| **Shravani** | `frontend/chat/`, `frontend/screens/` |
| **Shridhar** | `frontend/app/`, `frontend/components/`, `frontend/lib/`, `backend/config/`, `backend/core/`, `backend/projects/`, `backend/changes/`, `backend/files/` |

See [TEAM.md](TEAM.md), [PRODUCT.md](PRODUCT.md), and [API.md](API.md).

## Requirements

- **Node.js** LTS (v20+ or v24)
- **Python** 3.12+
- **Git**

## Quick Setup (Local Development)

### 1. Backend (Django REST)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py runserver
```

On macOS / Linux:
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000/api/v1/health/` to verify it is running.

> If `DATABASE_URL` in `backend/.env` is empty, Django uses local SQLite (`db.sqlite3`) so you can start right away. Set `DATABASE_URL` to your Supabase Postgres URL when ready.

### 2. Frontend (Next.js)

In a second terminal:

```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

On macOS / Linux:
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open `http://localhost:3000`.

### 3. Running Backend Checks

```powershell
cd backend
.venv\Scripts\Activate.ps1
python manage.py check
python manage.py test
```

## Important Rules

- Never commit `.env` or `.env.local` files or secret keys.
- Never put `GEMINI_API_KEY` or database credentials in `frontend/`.
- Keep the Gemini model name in `GEMINI_MODEL` inside `backend/.env`.
- Only **Shridhar** edits `backend/core/models.py` and creates database migrations.
- One project's data must never appear in another project.
