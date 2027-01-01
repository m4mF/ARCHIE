"""Receiver for DeepBide-Telemetry (schema 0.03, JSON lines over local TCP).

The game mod connects to us on 127.0.0.1. Every accepted observation must be
acknowledged with its message_id, otherwise the mod drops the connection.
Unchanged values are sent only once, so a fact stays valid until the connection
ends or the game starts loading.
"""

import json
import logging
import socket
import threading
import time

HOST = "127.0.0.1"
MAX_FRAME = 1024 * 1024
IDLE_TIMEOUT_S = 30  # the mod sends a heartbeat every 2 s
REJECTED = b'{"status":"rejected","error":"invalid_frame"}\n'


def clean(text, limit=160):
    """Game text goes into the prompt: one printable line, bounded length."""
    if not isinstance(text, str):
        return ""
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())[:limit]


def number(value):
    return value if type(value) in (int, float) and abs(value) < 2 ** 53 else None


class GameFacts:
    """Latest verified observations. Thread-safe."""

    def __init__(self):
        self.lock = threading.Lock()
        self.facts = {}
        self.connected = False
        self.vehicles = None  # optional VehicleNames, see vehicles.py

    def clear(self, keep=()):
        with self.lock:
            self.facts = {k: v for k, v in self.facts.items() if k in keep}

    def update(self, kind, payload):
        if kind == "MENU_STATE" and payload.get("is_loading") is True:
            self.clear()
        if kind == "JOURNAL_UNAVAILABLE":
            with self.lock:
                self.facts.pop("ACTIVE_QUEST", None)
                self.facts.pop("ACTIVE_OBJECTIVE", None)
            return
        with self.lock:
            self.facts[kind] = payload
        if kind == "VEHICLE_STATE" and self.vehicles:
            self.vehicles.observe(payload)

    def get(self, kind):
        with self.lock:
            return self.facts.get(kind) or {}

    def health(self):
        """(current, maximum) or None."""
        life = self.get("PLAYER_LIFE_STATE")
        cur, mx = number(life.get("health_current")), number(life.get("health_max"))
        return (max(0, cur), mx) if cur is not None and mx is not None and mx > 0 else None

    def context_lines(self, allows=lambda function: True):
        """Only what V can see on the HUD, in the journal or on the map."""
        if not self.connected:
            return []
        lines = []
        health = self.health()
        if health and allows("vitals"):
            lines.append(f"Health: {health[0] / health[1] * 100:.0f} percent.")
        combat = self.get("COMBAT_STATE").get("in_combat")
        if isinstance(combat, bool) and allows("combat_state"):
            lines.append("In combat right now." if combat else "Not in combat.")
        if not allows("situation"):
            return lines
        place = district_name(self.get("CURRENT_DISTRICT"))
        if place:
            lines.append(f"Location: {place}.")
        vehicle = self.vehicles.context_line() if self.vehicles and self.get("VEHICLE_STATE") else None
        if vehicle:
            lines.append(vehicle)
        job = clean(self.get("ACTIVE_QUEST").get("quest_title"))
        if job:
            lines.append(f'Tracked job: "{job}".')
        objective = clean(self.get("ACTIVE_OBJECTIVE").get("objective_text"))
        if objective:
            lines.append(f'Current objective: "{objective}".')
        return lines


def district_name(payload):
    """'Watson, Kabuki' from the native hierarchy, or '' without localized names."""
    levels = payload.get("native_hierarchy")
    names = []
    for level in levels if isinstance(levels, list) else []:
        name = clean(level.get("localized_name"), 60) if isinstance(level, dict) else ""
        if name and name not in names:
            names.append(name)
    return ", ".join(names) or clean(payload.get("current_localized_name"), 60)


def district_path(payload):
    """('Watson', 'Kabuki') without the bar, flat or room V is in: the game names those like Districts.Kabuki_LizziesBar."""
    levels = payload.get("native_hierarchy")
    names = []
    for level in levels if isinstance(levels, list) else []:
        if isinstance(level, dict) and "_" not in str(level.get("district_id")):
            name = clean(level.get("localized_name"), 60)
            if name and name not in names:
                names.append(name)
    return tuple(names[:2])


class TelemetryServer:
    """Accepts one game connection at a time and feeds on_event(kind, payload).

    on_event also gets the kinds CONNECTED and DISCONNECTED with an empty payload.
    """

    def __init__(self, facts, on_event, port=20770):
        self.facts, self.on_event = facts, on_event
        self.listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                self.listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            self.listener.bind((HOST, int(port)))
            self.listener.listen(1)
        except OSError:
            self.listener.close()
            raise
        self.port = self.listener.getsockname()[1]
        threading.Thread(target=self._run, name="DeepBide", daemon=True).start()

    def close(self):
        self.listener.close()

    def _run(self):
        while True:
            try:
                conn, _peer = self.listener.accept()
            except OSError:
                return
            with conn:
                logging.info("DeepBide | game connected")
                self.facts.clear()
                self.facts.connected = True
                self._notify("CONNECTED", {})
                reason = "error"
                try:
                    reason = self._serve(conn)
                except (ValueError, RecursionError) as error:
                    reason = f"invalid message: {error}"
                    try:
                        conn.sendall(REJECTED)
                    except OSError:
                        pass
                except OSError as error:
                    reason = str(error) or type(error).__name__
                finally:
                    self.facts.connected = False
                    self.facts.clear()
                    self._notify("DISCONNECTED", {})
                    logging.info("DeepBide | connection closed (%s)", reason)

    def _notify(self, kind, payload):
        try:
            self.on_event(kind, payload)
        except Exception:  # a bug in a reaction must not cut the game connection
            logging.exception("DeepBide | error in event %s", kind)

    def _serve(self, conn):
        conn.settimeout(IDLE_TIMEOUT_S)
        pending, seen = bytearray(), set()
        while True:
            try:
                data = conn.recv(65536)
            except socket.timeout:
                return f"{IDLE_TIMEOUT_S} s without data"
            if not data:
                return "the game disconnected"
            pending.extend(data)
            while (end := pending.find(b"\n")) != -1:
                line = bytes(pending[:end])
                del pending[:end + 1]
                if line.strip():
                    self._frame(conn, line, seen)
            if len(pending) > MAX_FRAME:
                raise ValueError("line too long")

    def _frame(self, conn, line, seen):
        frame = json.loads(line.decode("utf-8"))
        if not isinstance(frame, dict) or frame.get("schema_version") != "0.03":
            raise ValueError("schema_version 0.03 expected")
        if frame.get("control_type") == "heartbeat":
            self._reply(conn, {"status": "heartbeat", "session_id": frame.get("session_id")})
            return
        kind, payload, mid = frame.get("observation_type"), frame.get("payload"), frame.get("message_id")
        if not isinstance(kind, str) or not isinstance(mid, str) or len(mid) > 64:
            raise ValueError("incomplete observation")
        if payload == []:  # an empty Lua table may arrive as an array
            payload = {}
        if not isinstance(payload, dict):
            raise ValueError("payload is not an object")
        self._reply(conn, {"status": "accepted", "message_id": mid})
        if kind not in seen:
            seen.add(kind)
            logging.info("DeepBide | first message: %s", kind)
        self.facts.update(kind, payload)
        self._notify(kind, payload)

    @staticmethod
    def _reply(conn, reply):
        conn.sendall(json.dumps(reply, separators=(",", ":")).encode("utf-8") + b"\n")


def observation_frame(kind, payload, session, message_id):
    """A frame like the mod sends it. Used by --simulate-game and tests."""
    return (json.dumps({
        "schema_version": "0.03", "message_id": message_id, "session_id": session,
        "game_id": "cyberpunk-2077", "game_version": "2.5", "source": "chumpilot.cet",
        "observation_type": kind, "payload": payload, "confidence": 1.0,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }) + "\r\n").encode("utf-8")
