# DirectDine — Deployment Guide (Vercel + Render + Neon PostgreSQL)

DirectDine is architected as two independently deployable services backed by an external hosted PostgreSQL database:

| Component | Recommended Host | Root Directory | Purpose |
| --- | --- | --- | --- |
| **Database** | **Neon** (Serverless PostgreSQL) | — | Persistent PostgreSQL database independent of app restarts/redeploys |
| **Backend API** | **Render** (Web Service) | `backend` | FastAPI REST API + Alembic migrations + WebSocket KDS hub (`wss://`) |
| **Frontend SPA** | **Vercel** | `frontend` | React + Vite + TypeScript static SPA with SPA rewrites |

---

## Step 1 — Create Hosted PostgreSQL Database (Neon)

1. Sign up / sign in at https://neon.tech and create a new project named **`directdine`** (choose region closest to India, e.g. **AWS Singapore**).
2. Create (or use the default) database named **`directdine_db`**.
3. Copy the **Connection String** (pooled or direct; `sslmode=require` is included).
   - DirectDine's `backend/app/core/config.py` automatically normalizes `postgres://` and `postgresql://` URLs to `postgresql+psycopg://` for SQLAlchemy + `psycopg` v3.
   - **Important:** Use the **direct (non-pooler)** URL when running Alembic migrations if you ever encounter transactional DDL quirks on PgBouncer.

---

## Step 2 — Deploy FastAPI Backend on Render

1. Push your final merged `main` branch to GitHub.
2. On https://render.com, choose **New → Web Service** (or **New → Blueprint** using [render.yaml](../render.yaml)) and select `medhatiwarii/DirectDine-AiMILL`.
3. Configure the service:
   - **Root Directory:** `backend`
   - **Runtime:** Python 3 (`PYTHON_VERSION=3.11.9`)
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:**
     ```bash
     alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"
     ```
     *(Equivalent helper script: `sh scripts/start.sh`)*
   - **Health Check Path:** `/api/v1/health`
4. Add **Environment Variables** in Render (NEVER commit real values to GitHub):

| Key | Value |
| --- | --- |
| `APP_NAME` | `DirectDine` |
| `APP_ENV` | `production` |
| `DEBUG` | `false` |
| `PYTHON_VERSION` | `3.11.9` |
| `SECRET_KEY` | Generate a strong random string (>= 32 chars) — Render can auto-generate |
| `DATABASE_URL` | Paste your Neon PostgreSQL connection string |
| `CORS_ORIGINS` | `https://<your-project>.vercel.app` *(add exact Vercel URL after Step 3; no trailing slash required)* |

5. Deploy and verify `https://<your-backend>.onrender.com/api/v1/health` returns:
   ```json
   {"status":"ok","app":"DirectDine","environment":"production","database":"connected","database_engine":"postgresql","database_name":"directdine_db"}
   ```
6. **Seed the deployed database once** (from your local machine with `DATABASE_URL` temporarily set to the Neon URL in your shell — do NOT overwrite `backend/.env`!):
   ```powershell
   $env:DATABASE_URL="postgresql+psycopg://USER:PASS@HOST/directdine_db?sslmode=require"
   .\backend\.venv\Scripts\python.exe -m database.seed.seed
   Remove-Item Env:\DATABASE_URL
   ```

> **WebSockets on Render:** Render supports `wss://` WebSockets natively on Web Services. The KDS frontend automatically converts `https://...` → `wss://.../ws/kitchen?token=<jwt>` and retries connecting every 5 seconds if the socket drops (e.g., after Render free-tier spin-down).

---

## Step 3 — Deploy React Frontend on Vercel

1. On https://vercel.com, click **Add New → Project** and import `medhatiwarii/DirectDine-AiMILL`.
2. Configure:
   - **Framework Preset:** `Vite`
   - **Root Directory:** `frontend`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Add **Environment Variable** in Vercel:
   - `VITE_API_BASE_URL` = `https://<your-backend>.onrender.com/api/v1`
4. [frontend/vercel.json](../frontend/vercel.json) is already configured to rewrite all client routes (`/login`, `/kitchen`, `/order/spice-route-kitchen`, etc.) to `index.html`.
5. Deploy, copy your live `https://<your-project>.vercel.app` URL, and set **`CORS_ORIGINS`** on Render to that exact URL (then trigger a Render redeploy).

---

## Free-Tier Services & Usage Limits (Student Demo Notes)

| Service | Free Tier Limits | Impact / Paid Upgrade Note |
| --- | --- | --- |
| **Neon** | Free plan includes limited storage (typically ~0.5 GB) and compute hours; scales to zero after inactivity | First query after idle may take ~1–3s; paid plan removes compute pause & increases storage. |
| **Render** | Free Web Service spins down after ~15 min of inactivity; limited monthly instance hours | First request after sleep has a **~30–50s cold start**; active WebSockets disconnect on spin-down (KDS auto-reconnects). Upgrade to Starter (~$7/mo) for always-on KDS. |
| **Vercel** | Hobby plan is free for non-commercial student/personal projects with generous bandwidth | Commercial/team use requires Pro plan. |

---

## Post-Deployment Verification Checklist

Run through these checks against your **live deployed URLs** after completing Steps 1–3:

1. `GET https://<render-url>/api/v1/health` shows `database: "connected"` and `database_engine: "postgresql"`.
2. Open `https://<vercel-url>/login` and sign in as `owner@spiceroute.in`.
3. Open **Menu**, **Floor Plan**, **Orders**, **Kitchen Display** (verify `Live WebSocket` badge turns green), **POS & Billing**, **Inventory**, and **Finance & Reports**.
4. Open `https://<vercel-url>/order/spice-route-kitchen` in an incognito tab, test the **AI Quick-Order** box, place a simulated order, and confirm it appears live in the Kitchen Display.
5. Refresh deep routes (e.g., `/kitchen` and `/order/spice-route-kitchen`) to confirm Vercel rewrites work cleanly.
6. Confirm zero database credentials appear in browser DevTools Network/Sources or GitHub history.
