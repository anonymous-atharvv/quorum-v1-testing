# Quorum Development Guide

## Local Setup

To run the entire platform (Frontend + Backend) locally, simply use the `run.sh` script in the root directory:

```bash
./run.sh
```

This script will:
1. Initialize the Python virtual environment if it doesn't exist.
2. Install backend dependencies.
3. Start the FastAPI server at `http://localhost:8000`.
4. Install frontend dependencies if needed.
5. Start the Next.js development server at `http://localhost:3000`.

### Troubleshooting

- **Backend Logs**: `tail -f backend.log`
- **Frontend Logs**: `tail -f frontend.log`
- **Port Conflicts**: Ensure ports 8000 and 3000 are available.

## Backend Architecture

The backend is built with **FastAPI** and **SQLAlchemy**.
- **Database**: SQLite (default for dev: `backend/quorum.db`).
- **AI Agents**: Located in `backend/app/intelligence/agents/`.
- **API Routes**: Located in `backend/app/api/routers/`.
- **Env Template**: `backend/.env.example` (production-safe baseline).

## Frontend Architecture

The frontend is built with **Next.js 14** (App Router) and **TanStack Query**.
- **Styles**: Vanilla CSS + Tailwind for utility.
- **Design System**: Glassmorphism, dark-mode first, premium aesthetics.
- **Components**: Framer Motion for animations.

## Key Workflows

1. **Create Meeting**: `/meetings/new`
2. **Generate AI Survey**: On the meeting detail page, click "Generate AI Survey".
3. **Facilitator Brief**: Once surveys are analyzed, click "View Facilitator Brief".
4. **Live Session**: Click "Start Live Session" to enter the intelligence-monitored meeting.
5. **Post-Mortem**: End the live session to see the AI post-mortem report.
