#!/bin/bash

# Backend Server Start Script
# This script starts the FastAPI backend server

echo "🚀 Starting CyberAI Backend Server..."

# Navigate to backend directory
cd "$(dirname "$0")/backend" || exit 1

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8+ first."
    exit 1
fi

# Check if virtual environment exists
if [ -d "venv" ]; then
    echo "📦 Activating virtual environment..."
    source venv/bin/activate
elif [ -d ".venv" ]; then
    echo "📦 Activating virtual environment..."
    source .venv/bin/activate
fi

# Check if requirements are installed
if ! python3 -c "import uvicorn" 2>/dev/null; then
    echo "📥 Installing dependencies..."
    pip install -r requirements.txt
fi

# Check Firebase credentials
if [ -z "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
    if [ -f "threatos-1605-firebase-adminsdk-fbsvc-0870663132.json" ]; then
        export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/threatos-1605-firebase-adminsdk-fbsvc-0870663132.json"
        echo "✅ Using Firebase credentials from current directory"
    else
        echo "⚠️  Warning: GOOGLE_APPLICATION_CREDENTIALS not set. Firebase auth may not work."
    fi
fi

# Start the server
echo "🌟 Starting server on http://localhost:8000"
echo "📖 API docs available at http://localhost:8000/docs"
echo ""
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
