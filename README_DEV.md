# Quorum — Development Guide

## Quick Start

```bash
./run.sh
```

Starts both backend (`:8000`) and frontend (`:3000`). Logs:
- `tail -f backend.log`
- `tail -f frontend.log`

## Manual

**Backend:**
```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
npm install
npm run dev
```

## Debug

| Endpoint | Purpose |
|----------|---------|
| `http://localhost:3000` | Next.js frontend |
| `http://localhost:8000/docs` | Swagger API docs |
| `http://localhost:8000/health` | Backend health check |

## Environment

Copy `backend/.env.example` (if exists) or create `backend/.env`:
```
APP_ENV=development
SECRET_KEY=dev-secret-change-me-in-production-32chars!!
DATABASE_URL=sqlite+aiosqlite:///./quorum.db
```

AI features require `ANTHROPIC_API_KEY`. Without it, MockAI provides realistic fallback data.

## Common Tasks

| Task | Command |
|------|---------|
| Run backend tests | `cd backend && pytest` |
| Lint backend | `cd backend && ruff check .` |
| Type-check backend | `cd backend && mypy .` |
| Build frontend | `npm run build` |
| Create migration | `cd backend && alembic revision --autogenerate -m "desc"` |
| Run migration | `cd backend && alembic upgrade head` |
