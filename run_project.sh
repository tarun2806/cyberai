#!/bin/bash

# ThreatForgeAI - Startup Script

echo "Starting ThreatForgeAI System..."

# Function to kill processes on exit
cleanup() {
    echo "Shutting down..."
    kill $BACKEND_PID
    kill $FRONTEND_PID
    exit
}

trap cleanup SIGINT

# Start Backend
echo "Initializing Backend..."
cd backend
# Create venv if not exists
if [ ! -d "venv" ]; then
    echo "Creating Python Virtual Environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
    # Ensure any new requirements are installed
    pip install -r requirements.txt
fi

uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!
echo "Backend running on http://localhost:8000"

# Start Frontend
cd ../frontend
echo "Initializing Frontend..."
npm run dev &
FRONTEND_PID=$!
echo "Frontend running on http://localhost:3000"

# Keep script running
wait
