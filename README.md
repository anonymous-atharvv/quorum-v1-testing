<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://img.shields.io/badge/Quorum-Collective%20Intelligence-6C5CE7?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI0MCIgaGVpZ2h0PSI0MCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM2QzVDRTciIHN0cm9rZS13aWR0aD0iMiIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48cGF0aCBkPSJNMTIgM2MtLjUgMC0xIC4yLTEuNC41TTUgMTBjMC0yLjggMS4yLTUuMyAzLTdsNiA2Yy0xLjgtMS44LTQuNS0zLTctM00xMiAyMWMuNSAwIDEtLjIgMS40LS41TTE5IDE0YzAgMi44LTEuMiA1LjMtMyA3bC02LTZjMS44IDEuOCA0LjUgMyA3IDNNMTIgMTdhNSA1IDAgMSAwIDAtMTAgNSA1IDAgMCAwIDAgMTB6Ii8+PHBhdGggZD0iTTEyIDlhMyAzIDAgMSAxIDAgNiAzIDMgMCAwIDEgMC02eiIvPjwvc3ZnPg==">
    <img alt="Quorum" src="https://img.shields.io/badge/Quorum-Collective%20Intelligence-6C5CE7?style=for-the-badge">
  </picture>
</p>

<p align="center">
  <em>Make every group decision measurably better.</em>
</p>

<p align="center">
  <a href="#features"><strong>Features</strong></a> ·
  <a href="#quick-start"><strong>Quick Start</strong></a> ·
  <a href="#architecture"><strong>Architecture</strong></a> ·
  <a href="#project-structure"><strong>Project Structure</strong></a> ·
  <a href="#deployment"><strong>Deployment</strong></a> ·
  <a href="#contributing"><strong>Contributing</strong></a>
</p>

<p align="center">
  <img src="https://img.shields.io/github/license/anonymous-atharvv/quorum-v1-testing" alt="License">
  <img src="https://img.shields.io/github/languages/top/anonymous-atharvv/quorum-v1-testing" alt="TypeScript">
  <img src="https://img.shields.io/github/languages/code-size/anonymous-atharvv/quorum-v1-testing" alt="Code Size">
  <img src="https://img.shields.io/badge/python-3.12%2B-blue" alt="Python 3.12+">
</p>

<br>

**Quorum** is an open-source collective intelligence platform that uses AI to improve how teams make decisions. It surfaces hidden tensions before meetings, detects groupthink and dominance patterns in real-time, and tracks decision outcomes over time — building a measurable picture of your team's decision-making health.

---

## Features

<table>
<tr>
<td width="50%">

### 🧠 AI-Powered Anonymous Surveys
- Generate targeted pre-meeting questions with Claude AI
- Anonymous responses protected by HMAC-SHA256 hashing
- Tension maps reveal what people *actually* think but won't say aloud
- Consensus vs. disagreement analysis with confidence scoring

</td>
<td width="50%">

### ⚡ Live Meeting Intelligence
- Real-time HiPPO (Highest Paid Person's Opinion) detection
- Groupthink alerts when consensus forms faster than warranted
- Missing perspective prompts based on pre-survey tension data
- WebSocket-powered live dashboard with speaking distribution

</td>
</tr>
<tr>
<td width="50%">

### 📊 Decision Outcome Tracking
- Structured decision capture with options, assumptions, and dissenting views
- Automated 30/90/180-day outcome check-ins
- Prediction accuracy scoring and calibration analysis
- Group Intelligence Profile for your organization

</td>
<td width="50%">

### 🔒 Privacy by Design
- HMAC-SHA256 respondent anonymization
- Row-level security in PostgreSQL
- SOC 2 & GDPR ready architecture
- No login required for anonymous surveys

</td>
</tr>
</table>

---

## Quick Start

### Prerequisites
- **Node.js** 20+ & **npm**
- **Python** 3.12+ & **pip**
- **Redis** (for background tasks — optional in dev)

### One-Command Launch

```bash
./run.sh
```

This starts both the backend and frontend:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

### Manual Launch

**Terminal 1 — Backend:**
```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -e ".[dev]"
python3 init_db.py
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
npm install
npm run dev
```

> **Note**: Without an `ANTHROPIC_API_KEY`, AI features fall back to realistic mock data.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Cloudflare                           │
│              DNS · CDN · SSL · DDoS Protection              │
└─────────────────────────┬───────────────────────────────────┘
                          │
          ┌───────────────┴───────────────┐
          │                               │
┌─────────▼─────────┐         ┌───────────▼───────────┐
│   Next.js 14 SSR  │         │  FastAPI + Celery      │
│   (App Router)     │         │  Port 8000             │
│   Port 3000        │         │                        │
│                    │         │  AI Agents:            │
│  · React 18        │  HTTP   │  ┌─────────────────┐  │
│  · TanStack Query  │◄───────►│  │ Survey Designer  │  │
│  · Tailwind CSS    │         │  │ Tension Analyst  │  │
│  · Framer Motion   │         │  │ Live Intelligence│  │
│  · Zustand         │         │  │ Pattern Detector │  │
│                    │         │  │ Post-Mortem Gen  │  │
└────────────────────┘         │  └─────────────────┘  │
                               └───────────┬───────────┘
                                           │
                    ┌──────────────────────┴──────────────┐
                    │                                     │
          ┌─────────▼──────────┐               ┌─────────▼──────────┐
          │   PostgreSQL       │               │   Redis             │
          │   (Railway)        │               │   (Celery Broker)   │
          │                    │               │                     │
          │  · Organizations   │               │  · Task Queue       │
          │  · Users           │               │  · WebSocket Pub/Sub│
          │  · Meetings        │               │  · Cache            │
          │  · Decisions       │               └─────────────────────┘
          │  · Survey Responses│
          │  · Audit Logs      │
          └────────────────────┘
```

### Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | Next.js 14, React 18, TypeScript | SSR web app with App Router |
| **Styling** | Tailwind CSS, Framer Motion | Dark glassmorphism design system |
| **State** | TanStack Query, Zustand | Server state caching + client state |
| **Backend** | FastAPI, Python 3.12 | Async REST API |
| **Database** | SQLAlchemy (async) + PostgreSQL/SQLite | ORM with migrations via Alembic |
| **AI** | Anthropic Claude, MockAI fallback | Prompt-engineered intelligence agents |
| **Auth** | Custom JWT (HS256) w/ Auth0 support | Token-based authentication |
| **Workers** | Celery + Redis | Background task processing |
| **Infra** | Railway, Cloudflare, Docker | Hosting, CDN, containerization |

---

## Project Structure

```
├── src/                          # Frontend (Next.js)
│   ├── app/
│   │   ├── layout.tsx            # Root layout (dark mode, providers)
│   │   ├── page.tsx              # Landing / marketing page
│   │   ├── globals.css           # Design system (glassmorphism, badges, buttons)
│   │   ├── login/                # Sign-in page
│   │   ├── (app)/                # Authenticated route group
│   │   │   ├── dashboard/        # Main dashboard with stats & overview
│   │   │   ├── meetings/         # List, create, detail + live + report + brief
│   │   │   ├── decisions/        # Decision library with detail + check-ins
│   │   │   ├── intelligence/     # Group Intelligence Profile
│   │   │   └── settings/         # Team, billing, security settings
│   │   └── survey/[id]/          # Anonymous survey (no auth required)
│   ├── components/
│   │   ├── Providers.tsx         # React Query setup
│   │   └── layout/               # Sidebar, TopBar
│   └── lib/
│       ├── api.ts                # Axios client with auth interceptors
│       └── utils.ts              # Helpers (cn, formatDate, etc.)

├── backend/                      # Backend (FastAPI)
│   ├── app/
│   │   ├── main.py               # FastAPI app entry point
│   │   ├── api/
│   │   │   ├── auth.py           # JWT extraction & auth dependencies
│   │   │   └── routers/          # Route handlers
│   │   │       ├── auth.py       # POST /auth/login
│   │   │       ├── meetings.py   # CRUD /meetings
│   │   │       ├── surveys.py    # Survey generate, respond, tension-map
│   │   │       ├── decisions.py  # CRUD /decisions
│   │   │       ├── intelligence.py # Group Intelligence Profile
│   │   │       ├── orgs.py       # Org management
│   │   │       ├── sessions.py   # WebSocket live meetings
│   │   │       ├── outcomes.py   # Decision outcome check-ins
│   │   │       └── webhooks.py   # Stripe webhook
│   │   ├── core/
│   │   │   ├── config.py         # Environment settings (Pydantic)
│   │   │   ├── database.py       # SQLAlchemy engine & session
│   │   │   ├── jwt_utils.py      # Custom JWT encode/decode
│   │   │   ├── security.py       # HMAC anonymization, API keys
│   │   │   └── exceptions.py     # Structured error types
│   │   ├── models/models.py      # 14 SQLAlchemy tables
│   │   ├── schemas/schemas.py    # Pydantic request/response validation
│   │   ├── intelligence/
│   │   │   ├── prompts.py        # LLM prompt templates
│   │   │   ├── mock_ai.py        # Realistic mock AI fallback
│   │   │   └── agents/
│   │   │       ├── factory.py    # Real AI vs MockAI selector
│   │   │       ├── survey_designer.py
│   │   │       ├── tension_analyst.py
│   │   │       ├── live_agent.py
│   │   │       ├── pattern_detector.py
│   │   │       └── post_mortem_generator.py
│   │   └── workers/              # Celery background tasks
│   ├── alembic/                  # Database migrations
│   ├── tests/                    # Unit & integration tests
│   ├── Dockerfile
│   └── docker-compose.yml        # PostgreSQL + Redis + API
│
├── run.sh                        # One-command launch script
├── .gitignore
├── package.json
├── tsconfig.json
├── tailwind.config.ts
├── next.config.mjs
├── postcss.config.mjs
└── ProjectDetails/               # Product specifications & docs
```

---

## API Overview

All API endpoints are prefixed with `/api/v1`.

### Authentication
```http
POST /api/v1/auth/login
# Body: { "email": "...", "password": "..." }
# Response: { "access_token": "...", "user": { ... } }
```

### Meetings
```http
GET    /api/v1/meetings          # List (status: upcoming|past|all)
POST   /api/v1/meetings          # Create
GET    /api/v1/meetings/{id}     # Detail
PATCH  /api/v1/meetings/{id}     # Update
POST   /api/v1/meetings/{id}/end # End meeting
```

### Surveys
```http
POST /api/v1/meetings/{id}/survey/generate    # AI question generation
POST /api/v1/meetings/{id}/survey/respond     # Submit anonymous response
GET  /api/v1/meetings/{id}/survey/status      # Response rate
POST /api/v1/meetings/{id}/survey/tension-map # Generate tension map
```

### Decisions
```http
GET    /api/v1/decisions              # List
POST   /api/v1/decisions              # Create
GET    /api/v1/decisions/{id}         # Detail
POST   /api/v1/decisions/{id}/outcomes # Record check-in outcome
GET    /api/v1/decisions/{id}/audit-log # Export audit trail
```

### Live Sessions
```http
POST /api/v1/meetings/{id}/session/start           # Start live session
POST /api/v1/meetings/{id}/session/end             # End session
WS   /api/v1/meetings/{id}/session/stream          # WebSocket for real-time
```

### Intelligence
```http
GET  /api/v1/intelligence/profile   # Group Intelligence Profile
POST /api/v1/intelligence/refresh   # Recalculate patterns
```

Full interactive docs are available at `/docs` (dev mode only).

---

## AI Intelligence System

Quorum uses **prompt-engineered Claude AI agents** organized in a pipeline:

```
Meeting Created
      │
      ▼
┌──────────────┐      ┌──────────────────┐
│ Survey       │─────►│ Tension Analyst  │
│ Designer     │      │ (analyzes        │
│ (generates   │      │  responses →     │
│  questions)  │      │  tension map)    │
└──────────────┘      └────────┬─────────┘
                               │
              ┌────────────────┴────────────────┐
              │                                 │
              ▼                                 ▼
    ┌──────────────────┐              ┌──────────────────┐
    │ Live Intelligence │              │ Post-Mortem      │
    │ (real-time       │              │ Generator        │
    │  HiPPO, group-   │              │ (post-meeting    │
    │  think detection)│              │  analysis)        │
    └────────┬─────────┘              └────────┬─────────┘
             │                                  │
             └──────────┬───────────────────────┘
                        ▼
              ┌──────────────────┐
              │ Pattern Detector │
              │ (weekly batch —  │
              │  finds systematic│
              │  blind spots)    │
              └──────────────────┘
```

**Live Intelligence** uses a two-tier architecture:
1. **Rule-based checks** (~1ms): HiPPO detection via speaking time thresholds
2. **LLM evaluation** (<3s): Groupthink analysis only when precheck passes (saves cost)

When no `ANTHROPIC_API_KEY` is configured, all agents fall back to **MockAI** with realistic hardcoded responses.

---

## Workflow: A Complete Meeting Lifecycle

```
1. CREATE MEETING
   └─ Set title, agenda, invite participants
   
2. GENERATE AI SURVEY
   └─ Claude generates 4-6 targeted questions
   └─ Each participant gets an anonymous link
   
3. PARTICIPANTS RESPOND (anonymously)
   └─ HMAC-SHA256 hashed — facilitator cannot trace responses
   
4. GENERATE TENSION MAP
   └─ AI analyzes all responses → reveals hidden disagreements
   └─ Produces facilitator brief with opening question
   
5. START LIVE SESSION
   └─ WebSocket connects to backend
   └─ Real-time speaking distribution tracking
   └─ AI detects HiPPO, groupthink, missing perspectives
   
6. END MEETING → POST-MORTEM
   └─ AI generates structured report with decisions + assumptions
   └─ Success criteria for 30/90/180 day check-ins
   
7. TRACK OUTCOMES
   └─ Automated reminder emails at 30/90/180 days
   └─ Record what actually happened vs. what you predicted
   └─ Build your Group Intelligence Profile over time
```

---

## Deployment

### Railway (Recommended)

**Backend:**
1. Create a Railway project → New → GitHub Repo → root: `backend/`
2. Add PostgreSQL and Redis from Railway's marketplace
3. Set environment variables (see [Environment Variables](#environment-variables))

**Frontend:**
1. Create another service → same repo → root: `.` (project root)
2. Set `NEXT_PUBLIC_API_URL` to your backend URL
3. Railway auto-deploys on every push to `main`

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `APP_ENV` | ✓ | `development`, `staging`, or `production` |
| `SECRET_KEY` | ✓ | JWT signing secret (`openssl rand -hex 32`) |
| `DATABASE_URL` | ✓ | PostgreSQL connection string |
| `REDIS_URL` | ✓ | Redis connection string |
| `CORS_ORIGINS` | ✓ | Comma-separated allowed origins |
| `ANTHROPIC_API_KEY` | ✗ | Claude API key (mock fallback if absent) |
| `RESPONDENT_HASH_SECRET` | ✓ | Salt for HMAC anonymization |
| `SPEAKER_HASH_SECRET` | ✓ | Salt for speaker anonymization |
| `NEXT_PUBLIC_API_URL` | ✓ | Frontend → Backend API URL |

Full variable list in `backend/app/core/config.py`.

### Docker

```bash
cd backend
docker compose up -d    # PostgreSQL + Redis + API
```

---

## Project Details

Full product specifications are available in the [`ProjectDetails/`](./ProjectDetails/) directory:

| Document | Description |
|----------|-------------|
| `00_MASTER_BUILD_PROMPT.md` | Complete build specification |
| `01_PRD.md` | Product Requirements Document |
| `02_TECHNICAL_ARCHITECTURE.md` | System architecture |
| `03_AI_ENGINE.md` | AI agent design |
| `04_DATABASE_SCHEMA.md` | Full schema documentation |
| `05_API_SPECIFICATION.md` | All API endpoints |
| `06_BUSINESS_MODEL.md` | Pricing & business model |
| `07_USER_STORIES.md` | User stories |
| `08_TECH_STACK_MANIFEST.md` | Technology choices |
| `09_SECURITY_COMPLIANCE.md` | Security & compliance |
| `10_TESTING_STRATEGY.md` | Testing approach |
| `11_DEVOPS_RUNBOOKS.md` | Operations runbooks |

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit changes: `git commit -m 'Add feature'`
4. Push: `git push origin feature/my-feature`
5. Open a Pull Request

### Development Conventions

- **Frontend**: TypeScript strict mode, Tailwind utility classes, functional components
- **Backend**: Python 3.12+, async/await, type annotations, Ruff linting
- **Database**: Alembic migrations for schema changes
- **AI**: Prompt changes go in `prompts.py`, agent logic in `agents/`

---

## License

[MIT](LICENSE)

---

<p align="center">
  Built with ❤️ for better group decisions.
</p>
