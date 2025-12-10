#!/bin/bash

# Style Crafter Server Startup Script

set -e

# PORT is set from .env file - no default here to avoid conflicts

# Kill any existing process on the port
echo "Checking for existing processes on port $PORT..."
if lsof -ti:$PORT > /dev/null 2>&1; then
    echo "Killing existing process on port $PORT..."
    lsof -ti:$PORT | xargs kill -9 2>/dev/null || true
    sleep 1
fi

# Check for virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install/update dependencies
echo "Installing dependencies..."
echo "  Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1 || pip install -q --upgrade pip
echo "  Installing packages..."
pip install -r requirements.txt
echo "  ✓ Dependencies installed successfully!"

# Check for .env file
if [ ! -f ".env" ]; then
    echo "Warning: .env file not found. Creating template..."
    echo "OPENAI_API_KEY=your_api_key_here" > .env
    echo "PORT=80" >> .env
    echo "Created .env with PORT=80"
    echo "Please edit .env and add your OpenAI API key before starting the server."
    exit 1
fi

# Load environment variables
set -a
source .env
set +a

# Verify PORT is set
if [ -z "$PORT" ]; then
    echo "Error: PORT not set in .env file."
    echo "Please add PORT=80 (or your desired port) to .env"
    exit 1
fi

# Verify OpenAI API key is set
if [ -z "$OPENAI_API_KEY" ] || [ "$OPENAI_API_KEY" = "your_api_key_here" ]; then
    echo "Error: OPENAI_API_KEY not set in .env file."
    echo "Please edit .env and add your OpenAI API key."
    exit 1
fi

# Create necessary directories
mkdir -p static/generated
mkdir -p static/reference
mkdir -p static/ui

# Check if port 80 requires sudo
if [ "$PORT" = "80" ] && [ "$EUID" -ne 0 ]; then
    echo "Warning: Port 80 requires root privileges."
    echo "Restarting with sudo..."
    echo ""
    # Preserve environment and working directory
    exec sudo -E bash "$0" "$@"
fi

# Start the server
echo "Starting Style Crafter server on port $PORT..."
if [ "$PORT" = "80" ]; then
    echo "Server will be available at: http://localhost"
    echo "mDNS service: abbiesworld.local (no port needed - port 80 is default)"
else
    echo "Server will be available at: http://localhost:$PORT"
    echo "mDNS service: abbiesworld.local:$PORT"
fi
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

cd "$(dirname "$0")"
python -m src.server

