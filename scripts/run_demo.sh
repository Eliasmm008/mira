#!/bin/bash
# MIRA — Start all services for demo
# Usage: ./scripts/run_demo.sh

set -e

MIRA_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$MIRA_DIR"

echo "🏫 MIRA — Starting services..."
echo "================================"

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# 1. Ensure Mosquitto is running
if ! systemctl is-active --quiet mosquitto; then
    echo "[1/3] Starting Mosquitto MQTT broker..."
    sudo systemctl start mosquitto
else
    echo "[1/3] Mosquitto already running ✓"
fi

# 2. Wait for MQTT broker
sleep 1
echo "[2/3] Testing MQTT connection..."
mosquitto_pub -t "mira/test" -m "startup" -q 0 2>/dev/null && echo "  MQTT OK ✓" || echo "  MQTT FAILED ✗"

# 3. Start MIRA web server (includes MQTT subscribers + micro:bit gateway)
echo "[3/3] Starting MIRA web server..."
echo ""
echo "================================"
echo "🚀 Dashboard: http://$(hostname -I | awk '{print $1}'):8000"
echo "   Press Ctrl+C to stop"
echo "================================"
echo ""

python3 -m uvicorn web.app:app \
    --host 0.0.0.0 \
    --port 8000 \
    --log-level info
