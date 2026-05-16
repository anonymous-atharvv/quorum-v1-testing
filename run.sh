#!/bin/bash

# Quorum Local Run Script
# Starts both the FastAPI backend and Next.js frontend

# Colors for logging
GREEN='\033[0-32m'
BLUE='\033[0-34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 Starting Quorum Platform...${NC}"

# Get the root directory
ROOT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# Function to cleanup background processes on exit
cleanup() {
    echo -e "\n${BLUE}🛑 Shutting down...${NC}"
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    exit
}

trap cleanup SIGINT SIGTERM

if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo -e "${YELLOW}⚠️  Warning: ANTHROPIC_API_KEY is not set.${NC}"
    echo "   Intelligence features will fall back to Mock AI."
fi

# 1. Start Backend
echo -e "${GREEN}📡 Starting Backend (FastAPI)...${NC}"
cd "$ROOT_DIR/backend"
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
    pip install -e .
else
    source venv/bin/activate
fi

# Ensure database is initialized
if [ ! -f "quorum.db" ]; then
    echo "Initializing database..."
    python3 init_db.py
fi

uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --log-level debug > ../backend.log 2>&1 &
BACKEND_PID=$!
echo -e "   - Backend running at http://localhost:8000 (PID: $BACKEND_PID)"

# 2. Start Frontend
echo -e "${GREEN}💻 Starting Frontend (Next.js)...${NC}"
cd "$ROOT_DIR"
if [ ! -d "node_modules" ]; then
    echo "Installing frontend dependencies..."
    npm install
fi

npm run dev > frontend.log 2>&1 &
FRONTEND_PID=$!
echo -e "   - Frontend running at http://localhost:3000 (PID: $FRONTEND_PID)"

echo -e "\n${BLUE}✨ Quorum is live!${NC}"
echo "   - View Logs: tail -f backend.log frontend.log"
echo "   - Press Ctrl+C to stop everything."

# Keep the script running to wait for cleanup
wait
