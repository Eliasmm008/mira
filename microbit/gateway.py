"""MIRA micro:bit Gateway — Reads serial from gateway micro:bit and publishes to MQTT.

Gateway micro:bit receives radio messages from student devices
and forwards them via USB Serial to the Pi.

Message format from gateway: "STUDENT_ID:VOTE\n" (e.g., "3:A\n")
"""

import json
import serial
import threading
import time
from collections import defaultdict

from core.config import config
from core.mqtt_handler import mqtt_handler


class MicrobitGateway:
    """Reads student votes from gateway micro:bit via USB Serial."""

    def __init__(self):
        self.serial_conn = None
        self.votes: dict[str, str] = {}  # student_id → last vote
        self.poll_active: bool = False
        self._thread: threading.Thread | None = None
        self._running: bool = False

    def connect(self):
        """Open serial connection to gateway micro:bit."""
        try:
            self.serial_conn = serial.Serial(
                port=config.MICROBIT_SERIAL_PORT,
                baudrate=config.MICROBIT_BAUD_RATE,
                timeout=1,
            )
            print(f"[micro:bit] Connected to {config.MICROBIT_SERIAL_PORT}")
        except serial.SerialException as e:
            print(f"[micro:bit] Failed to connect: {e}")
            print("[micro:bit] Check: ls /dev/ttyACM*")

    def start(self):
        """Start reading serial in background thread."""
        if self.serial_conn is None:
            self.connect()
        if self.serial_conn is None:
            return

        self._running = True
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()
        print("[micro:bit] Gateway listener started")

    def stop(self):
        """Stop reading serial."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
        if self.serial_conn:
            self.serial_conn.close()
        print("[micro:bit] Gateway listener stopped")

    def start_poll(self):
        """Start a new poll — clear previous votes."""
        self.votes.clear()
        self.poll_active = True
        print("[micro:bit] New poll started")

    def stop_poll(self):
        """Stop accepting votes."""
        self.poll_active = False
        print(f"[micro:bit] Poll ended. Results: {self.get_results()}")

    def get_results(self) -> dict:
        """Get current poll results."""
        count_a = sum(1 for v in self.votes.values() if v == "A")
        count_b = sum(1 for v in self.votes.values() if v == "B")
        total = count_a + count_b
        return {
            "a": count_a,
            "b": count_b,
            "total": total,
            "percent_a": round(count_a / total * 100) if total > 0 else 0,
            "percent_b": round(count_b / total * 100) if total > 0 else 0,
            "voters": list(self.votes.keys()),
        }

    def _read_loop(self):
        """Background loop: read serial lines and publish to MQTT."""
        while self._running:
            try:
                if self.serial_conn and self.serial_conn.in_waiting:
                    line = self.serial_conn.readline().decode("utf-8").strip()
                    if ":" in line:
                        self._process_vote(line)
            except (serial.SerialException, UnicodeDecodeError) as e:
                print(f"[micro:bit] Serial error: {e}")
                time.sleep(1)
            time.sleep(0.05)

    def _process_vote(self, message: str):
        """Process a vote message like '3:A'."""
        parts = message.split(":")
        if len(parts) != 2:
            return

        student_id, vote = parts[0].strip(), parts[1].strip().upper()
        if vote not in ("A", "B"):
            return

        # Store vote (last vote wins — student can change answer)
        self.votes[student_id] = vote

        # Publish to MQTT for dashboard
        mqtt_handler.publish(config.TOPIC_VOTES, {
            "student_id": student_id,
            "vote": vote,
            "results": self.get_results(),
        })

        print(f"[micro:bit] Student {student_id} voted {vote}")


# Singleton
microbit_gateway = MicrobitGateway()
