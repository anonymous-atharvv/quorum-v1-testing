# Quorum — Collective Intelligence Platform

- **Frontend:** Next.js 14 (App Router) → Railway + Cloudflare CDN/DNS
- **Backend:** FastAPI + SQLAlchemy → Railway
- **Database:** Railway PostgreSQL
- **CI/CD:** GitHub Actions → Railway auto-deploy

---

## Architecture

```
                           Cloudflare
                      ┌──────────────────┐
  User ──https──►     │  DNS (orange cloud)│
                      │  CDN + SSL + DDoS  │
                      └────────┬──────────┘
                               │
                  ┌────────────┴────────────┐
                  │                         │
           Railway (Frontend)        Railway (Backend)
        ┌────────────────────┐    ┌────────────────────┐
        │  Next.js SSR       │    │  FastAPI + Celery   │
        │  Auth0 middleware   │    │  + Alembic          │
        │  Port 3000          │    │  Port 8000          │
        └────────────────────┘    └──────┬─────────────┘
                                         │
                           ┌─────────────┴─────────────┐
                           │                           │
                      Railway Postgres           Railway Redis
```

**Why this approach:**
- Full Next.js support (SSR, middleware, Auth0, WebSockets) — no compatibility issues
- Cloudflare in front provides CDN caching, SSL termination, DDoS protection
- Both services on Railway — single billing, simple management
- Auth0 works out of the box with server-side middleware

---

## Prerequisites

| Tool | Purpose |
|------|---------|
| [GitHub](https://github.com) account | Source code & CI/CD |
| [Railway](https://railway.app) account | Host frontend + backend + DB |
| [Cloudflare](https://dash.cloudflare.com) account | DNS, CDN, SSL for frontend |
| [Auth0](https://auth0.com) account | Authentication |
| Node.js 20+ | Local development |
| Python 3.12+ | Local development |

---

## Step-by-Step Deployment

### Step 1 — Backend: Deploy to Railway

```bash
# 1. Create Railway project
#    https://railway.app → New Project → Deploy from GitHub
#    select your repo → root: backend
#    Railway auto-detects backend/Dockerfile

# 2. Add PostgreSQL
#    New → Database → Add PostgreSQL
#    Copy DATABASE_URL from Connect tab

# 3. Add Redis (for Celery)
#    New → Database → Add Redis
#    Copy REDIS_URL

# 4. Set environment variables
```

| Variable | Value | Source |
|----------|-------|--------|
| `APP_ENV` | `production` | — |
| `SECRET_KEY` | `openssl rand -hex 32` | generate |
| `DEBUG` | `false` | — |
| `DATABASE_URL` | *(postgres URL)* | Railway Postgres |
| `REDIS_URL` | *(redis URL)* | Railway Redis |
| `REDIS_REQUIRED` | `true` | — |
| `CORS_ORIGINS` | `["https://app.yourdomain.com","https://your-frontend.railway.app"]` | your domains |
| `CORS_ALLOW_CREDENTIALS` | `true` | — |
| `AUTO_INIT_DB` | `true` | — |
| `WEB_CONCURRENCY` | `4` | — |
| `AUTH0_DOMAIN` | `your-tenant.auth0.com` | Auth0 |
| `AUTH0_CLIENT_ID` | *(Auth0 app ID)* | Auth0 |
| `AUTH0_CLIENT_SECRET` | *(Auth0 secret)* | Auth0 |
| `AUTH0_AUDIENCE` | `https://api.quorum.ai` | Auth0 |
| `ANTHROPIC_API_KEY` | *(optional)* | Anthropic |
| `OPENAI_API_KEY` | *(optional)* | OpenAI |
| `RESPONDENT_HASH_SECRET` | `openssl rand -hex 32` | generate |
| `SPEAKER_HASH_SECRET` | `openssl rand -hex 32` | generate |
| `SENTRY_DSN` | *(optional)* | Sentry |

**Verify:**
```bash
curl https://your-backend.railway.app/health/live
curl https://your-backend.railway.app/health/ready
```

---

### Step 2 — Frontend: Deploy to Railway

```bash
# 1. Create a second service in the same Railway project
#    New → GitHub Repo → same repo → root: . (project root)
#    Railway auto-detects root Dockerfile

# 2. Set environment variables
```

| Variable | Value | Source |
|----------|-------|--------|
| `NEXT_PUBLIC_API_URL` | `https://your-backend.railway.app/api/v1` | your backend |
| `NEXT_PUBLIC_WS_URL` | `wss://your-backend.railway.app` | your backend |
| `AUTH0_DOMAIN` | `your-tenant.auth0.com` | Auth0 |
| `AUTH0_CLIENT_ID` | *(Auth0 app ID)* | Auth0 |
| `AUTH0_CLIENT_SECRET` | *(Auth0 secret)* | Auth0 |
| `AUTH0_SECRET` | `openssl rand -hex 32` | generate |
| `AUTH0_AUDIENCE` | `https://api.quorum.ai` | Auth0 |
| `APP_BASE_URL` | `https://your-frontend.railway.app` | Railway URL |
| `NEXT_OUTPUT_MODE` | `standalone` | — |

**Verify:**
```bash
curl -sI https://your-frontend.railway.app | head -5
```

---

### Step 3 — Cloudflare DNS & CDN

**3.1 Add your domain**

1. Cloudflare Dashboard → Add a Site → enter your domain (e.g., `quorum.ai`)
2. Update nameservers at your registrar to Cloudflare's
3. Wait ~5 min for propagation

**3.2 Create DNS records**

| Type | Name | Content | Proxy |
|------|------|---------|-------|
| `CNAME` | `app` | `your-frontend.railway.app` | **Proxied** (orange) |
| `CNAME` | `api` | `your-backend.railway.app` | DNS only (grey) |

Proxied (orange cloud) means:
- Traffic flows through Cloudflare → CDN caching
- SSL termination at Cloudflare edge
- DDoS protection
- User sees Cloudflare IP, not Railway IP

**3.3 Update Auth0**

Auth0 Dashboard → Applications → Quorum:

| Field | Value |
|-------|-------|
| Allowed Callback URLs | `https://app.yourdomain.com/api/auth/callback` |
| Allowed Logout URLs | `https://app.yourdomain.com` |
| Allowed Web Origins | `https://app.yourdomain.com` |

**3.4 Update frontend env & redeploy**

```
APP_BASE_URL = https://app.yourdomain.com
```

Railway auto-redeploys on env change. Or trigger manually:
```bash
npx @railway/cli up --service quorum-frontend
```

**3.5 Update backend CORS**

```
CORS_ORIGINS = ["https://app.yourdomain.com"]
```

---

### Step 4 — CI/CD Pipeline

**4.1 Enable Railway GitHub Integration (recommended)**

1. Railway Dashboard → Project → Settings → GitHub Integration
2. Connect your repo
3. Railway auto-deploys on every push to `main`

Service root mapping:
- **Frontend:** `.` (root) — watches `src/`, `package.json`, `Dockerfile`, etc.
- **Backend:** `backend/` — watches `backend/` directory

**4.2 GitHub Actions CI**

Push to `main` or open a PR:
- Lint frontend (`next lint`)
- Lint backend (`ruff`)
- Type-check backend (`mypy`)
- Test backend (`pytest`)

**4.3 GitHub Secrets**

```bash
gh secret set RAILWAY_DEPLOY_TOKEN --repo your-org/quorum-web
gh secret set NEXT_PUBLIC_API_URL --repo your-org/quorum-web
gh secret set NEXT_PUBLIC_WS_URL --repo your-org/quorum-web
gh secret set CLOUDFLARE_API_TOKEN --repo your-org/quorum-web
gh secret set CLOUDFLARE_ACCOUNT_ID --repo your-org/quorum-web
```

---

### Step 5 — Verify End-to-End

```bash
# Backend health
curl https://api.yourdomain.com/health/live
curl https://api.yourdomain.com/health/ready

# Frontend loads through Cloudflare
curl -sI https://app.yourdomain.com
# → cf-cache-status: HIT/MISS  (Cloudflare is active)

# CORS works
curl -s -D - -o /dev/null \
  -H "Origin: https://app.yourdomain.com" \
  -H "Access-Control-Request-Method: GET" \
  -X OPTIONS \
  https://api.yourdomain.com/api/v1/health

# Login
open https://app.yourdomain.com/login
```

---

## Local Development

```bash
./run.sh
# Frontend: http://localhost:3000
# Backend:  http://localhost:8000

# OR backend only via Docker:
cd backend && docker compose up -d
```

---

## Production Checklist

- [ ] `APP_ENV=production`, `DEBUG=false`
- [ ] `SECRET_KEY` = strong random value (`openssl rand -hex 32`)
- [ ] CORS origins list only your domains
- [ ] Cloudflare proxy enabled (orange cloud) for frontend
- [ ] `AUTH0_SECRET` = strong random value
- [ ] Sentry DSN configured for error monitoring
- [ ] Railway deployment alerts enabled
- [ ] Health endpoints monitored: `/health/live`, `/health/ready`
- [ ] `WEB_CONCURRENCY=4` for 2vCPU Railway instance
- [ ] Redis enabled for Celery background tasks
- [ ] Cloudflare Pages caching rules configured for static assets
