#!/bin/bash

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}🚀 Initializing ThreatForgeAI Live Share sequence...${NC}"

# Check if servers are running (rudimentary check)
# We assume the user has run ./run_project.sh or started them manually
if ! lsof -i :8000 > /dev/null; then
    echo -e "${YELLOW}⚠️  Warning: Backend (Port 8000) does not seem to be running.${NC}"
    echo "   Please start the backend in a separate terminal."
fi

if ! lsof -i :3000 > /dev/null; then
    echo -e "${YELLOW}⚠️  Warning: Frontend (Port 3000) does not seem to be running.${NC}"
    echo "   Please start the frontend in a separate terminal."
fi

echo -e "\n${BLUE}--- Step 1: Establishing Backend Tunnel ---${NC}"
echo "Requesting public URL for port 8000..."

# Start backend tunnel in background
# We use a randomized subdomain to avoid collision if possible, or just let localtunnel assign one
# Using a temp file to capture output because npx localtunnel output can be tricky
npx localtunnel --port 8000 > .backend_url.txt 2>&1 &
BT_PID=$!

# Wait a moment for URL to generate
sleep 5
BACKEND_URL=$(grep -o 'https://[^ ]*' .backend_url.txt)

if [ -z "$BACKEND_URL" ]; then
    echo -e "${RED}❌ Failed to get Backend URL. Is localtunnel working?${NC}"
    cat .backend_url.txt
    kill $BT_PID
    exit 1
fi

echo -e "${GREEN}✅ Backend is live at: $BACKEND_URL${NC}"

echo -e "\n${BLUE}--- Step 2: Configuration Required ---${NC}"
echo -e "${YELLOW}⚠️  CRITICAL ACTION REQUIRED:${NC}"
echo "For external users to use the app, the Frontend must know to talk to this public Backend URL."
echo "1. Stop your running Frontend (Ctrl+C)."
echo "2. Edit ${BLUE}frontend/.env.local${NC} and set:"
echo -e "   ${GREEN}NEXT_PUBLIC_API_URL=$BACKEND_URL${NC}"
echo "3. Restart the Frontend: ${BLUE}npm run dev${NC}"
echo "4. Come back here and press ENTER to continue sharing the frontend."
read -p "Press ENTER once you have updated the config and restarted the frontend..."

echo -e "\n${BLUE}--- Step 3: Establishing Frontend Tunnel ---${NC}"
npx localtunnel --port 3000 > .frontend_url.txt 2>&1 &
FT_PID=$!

sleep 5
FRONTEND_URL=$(grep -o 'https://[^ ]*' .frontend_url.txt)

if [ -z "$FRONTEND_URL" ]; then
    echo -e "${RED}❌ Failed to get Frontend URL.${NC}"
    cat .frontend_url.txt
    kill $BT_PID $FT_PID
    exit 1
fi

echo -e "\n${GREEN}🎉 PROJECT IS LIVE!${NC}"
echo -e "🔗 Share this URL with anyone: ${GREEN}$FRONTEND_URL${NC}"
echo -e "   (Backend is serving at: $BACKEND_URL)"

echo -e "\n${YELLOW}Press Ctrl+C to stop sharing.${NC}"

# Cleanup on exit
trap "kill $BT_PID $FT_PID; rm .backend_url.txt .frontend_url.txt; exit" INT
wait $BT_PID $FT_PID
