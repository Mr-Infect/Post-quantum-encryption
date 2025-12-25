#!/bin/bash
# PCQ Messenger - Server Launcher
# This script starts the chat server

set -e

echo "╔════════════════════════════════════════════════════════════╗"
echo "║              PCQ Messenger - Server Launcher               ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3 first."
    exit 1
fi

# Get configuration
HOST=${1:-0.0.0.0}
PORT=${2:-8080}
METRICS_PORT=${3:-9090}

echo "🚀 Starting PCQ Messenger Server..."
echo ""
echo "Configuration:"
echo "  WebSocket: $HOST:$PORT"
echo "  Metrics: $HOST:$METRICS_PORT"
echo ""
echo "⚠️  Note: Using simulated Kyber (liboqs not installed)"
echo "   For real quantum resistance, use Docker deployment"
echo ""

# Start server
python3 -m app.server --host $HOST --port $PORT --metrics-port $METRICS_PORT
