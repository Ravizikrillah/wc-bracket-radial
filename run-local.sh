#!/bin/bash
# run-local.sh - Run wc-bracket local dev server

# Set port, default to 8000 if not specified
PORT=${1:-8000}

# Get directory where script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

# Check if python3 is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: python3 is not installed or not in PATH."
    exit 1
fi

# Check if port is available, if not, find the next available port
ORIGINAL_PORT=$PORT
while lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; do
    PORT=$((PORT+1))
done

if [ "$PORT" -ne "$ORIGINAL_PORT" ]; then
    echo "⚠️  Port $ORIGINAL_PORT is already in use. Switching to port $PORT."
fi

echo "🚀 Starting local dev server on port $PORT..."
echo "🌐 Opening http://localhost:$PORT in browser..."

# Open browser after a short delay
if [[ "$OSTYPE" == "darwin"* ]]; then
    (sleep 1 && open "http://localhost:$PORT") &
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    (sleep 1 && xdg-open "http://localhost:$PORT") &
fi

# Run the proxy server
python3 proxy_server.py "$PORT"
