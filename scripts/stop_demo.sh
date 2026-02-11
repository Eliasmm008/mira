#!/bin/bash
# MIRA — Stop all services
# Usage: ./scripts/stop_demo.sh

echo "🛑 MIRA — Stopping services..."

# Kill MIRA processes
pkill -f "uvicorn web.app" 2>/dev/null && echo "  Web server stopped ✓" || echo "  Web server not running"

echo "✅ MIRA stopped."
echo "Note: Mosquitto left running (system service)."
