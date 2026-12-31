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

## Deployment Guide (Supabase + Render + Vercel)

Follow these steps in order so every URL and key matches:

### Step 1: Supabase (Database + Google Login)
1. Create a project on [supabase.com](https://supabase.com).
2. Go to **Project Settings → API** and copy:
   - **Project URL** (`https://<YOUR_REF>.supabase.co`)
   - **anon / public key**
3. Go to **Project Settings → Database** and copy the Postgres **Connection string (URI)** (use the Transaction/Session pooler URI if IPv4 is needed).
4. In **Authentication → Providers → Google**, enable Google and paste your Google Cloud OAuth Client ID and Client Secret (set the Google Cloud Authorized Redirect URI to `https://<YOUR_REF>.supabase.co/auth/v1/callback`).
5. **Run migrations now** (from your laptop with `DATABASE_URL` set in `backend/.env`, or let Render run `build.sh` on first deploy):
   ```powershell
   cd backend
   .venv\Scripts\Activate.ps1
   python manage.py migrate
   ```
6. **Immediately after migrations finish**, open **Supabase → SQL Editor**, paste the entire contents of `backend/core/sql/supabase_rls.sql`, and click **Run**. This locks down all `public` tables (including `project_tasks` and Django's system tables) so direct client access is blocked.

### Step 2: Render (Django Backend)
1. Create a **New Web Service** on [render.com](https://render.com) connected to your GitHub repo.
2. Set:
   - **Root Directory:** `backend`
   - **Build Command:** `./build.sh`
   - **Start Command:** `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
3. Add these **Environment Variables** on Render:
   - `DJANGO_SECRET_KEY` = a long random secret string
   - `DJANGO_DEBUG` = `False`
   - `DJANGO_ALLOWED_HOSTS` = `<your-render-app>.onrender.com`
   - `DATABASE_URL` = your Supabase Postgres URI from Step 1
   - `SUPABASE_URL` = `https://<YOUR_REF>.supabase.co`
   - `GEMINI_API_KEY` = Om's Gemini API key (backend only)
   - `GEMINI_MODEL` = `gemini-3.8-flash`
   - `CORS_ALLOWED_ORIGINS` = `http://localhost:3000` (update after Step 3 with your Vercel URL)
   - `CSRF_TRUSTED_ORIGINS` = `https://<your-render-app>.onrender.com` (and add your Vercel URL after Step 3)
4. Deploy and check `https://<your-render-app>.onrender.com/api/v1/health/`.

### Step 3: Vercel (Next.js Frontend)
1. Import the GitHub repo on [vercel.com](https://vercel.com) with **Root Directory** set to `frontend`.
2. Add these **Environment Variables** on Vercel (public keys only — never add `GEMINI_API_KEY` or `DATABASE_URL`):
   - `NEXT_PUBLIC_API_URL` = `https://<your-render-app>.onrender.com/api/v1`
   - `NEXT_PUBLIC_SUPABASE_URL` = `https://<YOUR_REF>.supabase.co`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY` = your Supabase `anon` key
3. Deploy and copy your live Vercel URL (`https://<your-app>.vercel.app`).

### Step 4: Connect Redirect URLs & CORS
1. In **Supabase → Authentication → URL Configuration**:
   - **Site URL:** `https://<your-app>.vercel.app`
   - **Redirect URLs:** add both:
     - `http://localhost:3000/auth/callback`
     - `https://<your-app>.vercel.app/auth/callback`
2. In **Render → Environment Variables**, update:
   - `CORS_ALLOWED_ORIGINS` = `https://<your-app>.vercel.app`
   - `CSRF_TRUSTED_ORIGINS` = `https://<your-render-app>.onrender.com,https://<your-app>.vercel.app`

## Important Rules

- Never commit `.env` or `.env.local` files or secret keys.
- Never put `GEMINI_API_KEY` or database credentials in `frontend/`.
- Keep the Gemini model name in `GEMINI_MODEL` inside `backend/.env`.
- Only **Shridhar** edits `backend/core/models.py` and creates database migrations.
- One project's data must never appear in another project.
