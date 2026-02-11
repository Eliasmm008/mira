"""MIRA Web Server — FastAPI with WebSocket for real-time dashboard."""

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse

from core.config import config
from core.mqtt_handler import mqtt_handler
from core.openai_client import voice_assistant
from sensors.air_quality import air_monitor
from sensors.alerts import alert_manager
from microbit.gateway import microbit_gateway


# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.connections.append(ws)
        print(f"[WS] Client connected. Total: {len(self.connections)}")

    def disconnect(self, ws: WebSocket):
        self.connections.remove(ws)
        print(f"[WS] Client disconnected. Total: {len(self.connections)}")

    async def broadcast(self, message: dict):
        """Send message to all connected clients."""
        dead = []
        for ws in self.connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.connections.remove(ws)


ws_manager = ConnectionManager()


# MQTT → WebSocket bridge
def on_sensor_data(topic: str, data):
    """Forward sensor data to dashboard via WebSocket."""
    air_monitor.update(topic, data)
    alert_manager.check(topic, data)
    asyncio.run_coroutine_threadsafe(
        ws_manager.broadcast({"type": "sensor", "data": air_monitor.get_current_json()}),
        loop,
    )


def on_vote_data(topic: str, data):
    """Forward vote data to dashboard."""
    asyncio.run_coroutine_threadsafe(
        ws_manager.broadcast({"type": "vote", "data": data}),
        loop,
    )


def on_alert_data(topic: str, data):
    """Forward alerts to dashboard."""
    asyncio.run_coroutine_threadsafe(
        ws_manager.broadcast({"type": "alert", "data": data}),
        loop,
    )


# App lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    global loop
    loop = asyncio.get_event_loop()

    # Start MQTT
    mqtt_handler.connect()
    mqtt_handler.subscribe(config.TOPIC_CO2, on_sensor_data)
    mqtt_handler.subscribe(config.TOPIC_VOTES, on_vote_data)
    mqtt_handler.subscribe(config.TOPIC_ALERTS, on_alert_data)

    # Start micro:bit gateway
    microbit_gateway.start()

    print(f"[MIRA] Dashboard: http://{config.WEB_HOST}:{config.WEB_PORT}")
    yield

    # Cleanup
    microbit_gateway.stop()
    mqtt_handler.disconnect()


# FastAPI app
app = FastAPI(title="MIRA Dashboard", lifespan=lifespan)

BASE_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/")
async def dashboard(request: Request):
    """Main dashboard page."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    """WebSocket endpoint for real-time updates."""
    await ws_manager.connect(ws)
    try:
        while True:
            # Receive commands from dashboard
            data = await ws.receive_json()
            cmd = data.get("command")

            if cmd == "start_poll":
                microbit_gateway.start_poll()
                await ws.send_json({"type": "poll_status", "data": {"active": True}})

            elif cmd == "stop_poll":
                microbit_gateway.stop_poll()
                results = microbit_gateway.get_results()
                await ws.send_json({"type": "poll_results", "data": results})

            elif cmd == "ask_voice":
                await ws.send_json({"type": "voice_status", "data": {"status": "listening"}})
                try:
                    result = await voice_assistant()
                    await ws.send_json({"type": "voice_result", "data": result})
                except Exception as e:
                    await ws.send_json({"type": "voice_error", "data": {"error": str(e)}})

            elif cmd == "trigger_breathe":
                # Trigger CO₂ rise for emulator demo
                mqtt_handler.publish(config.TOPIC_DEMO_TRIGGER, "breathe")

    except WebSocketDisconnect:
        ws_manager.disconnect(ws)


@app.get("/api/sensors")
async def get_sensors():
    """REST endpoint: current sensor data."""
    return JSONResponse(air_monitor.get_current_json())


@app.get("/api/sensors/history")
async def get_sensor_history():
    """REST endpoint: sensor history for charts."""
    return JSONResponse(air_monitor.get_history_json())


@app.get("/api/votes")
async def get_votes():
    """REST endpoint: current poll results."""
    return JSONResponse(microbit_gateway.get_results())


@app.get("/api/alerts")
async def get_alerts():
    """REST endpoint: recent alerts."""
    return JSONResponse(alert_manager.get_recent())


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=config.WEB_HOST, port=config.WEB_PORT)
