"""Turns the game's internal vehicle id into something A.R.C.H.I.E. can talk about.

Telemetry reports the record id of the vehicle V sits in, e.g.
"Vehicle.yv_rsq_customisable", or only its hash "<TDBID:1A2B3C4D:1B>". For cars
added by a mod the best readable name is the name of the mod folder that defines
the record, e.g. "Audi RSQ". The search runs once per car, in the background.
"""

import json
import logging
from pathlib import Path
import re
import threading
import zlib

HASHED = re.compile(r"TDBID:([0-9A-F]{8}):([0-9A-F]{2})", re.I)
RECORD = re.compile(r"^\s*(?:Vehicle\.)?(\w+)\s*:", re.M)


def readable(record):
    """'Vehicle.v_sport1_quadra_turbo_player' -> 'quadra turbo'"""
    words = record.split(".")[-1].split("_")
    skip = re.compile(r"v|player|base|default|(sport|standard|utility|sportbike|exotic|muscle)\d*|\d+", re.I)
    return " ".join(w for w in words if w and not skip.fullmatch(w))


class LastVehicle:
    """The vehicle V drove last, per playthrough and beyond a restart: only another one is worth a remark (m4mF, 2026-12-28).

    Call it with a record id: True if it is another vehicle than before. From then on it is the last one."""

    def __init__(self, path, playthrough=lambda: ""):
        self.path, self.playthrough = path, playthrough
        try:
            self.last = {str(name): str(key) for name, key in json.loads(path.read_text(encoding="utf-8")).items()}
        except (OSError, ValueError, AttributeError):
            self.last = {}

    def __call__(self, record):
        name = self.playthrough() or ""
        key = "" if HASHED.search(record) else readable(record)  # some models have a second record, e.g. for a job
        key = key or record
        if self.last.get(name) == key:
            return False
        self.last[name] = key
        try:
            self.path.parent.mkdir(exist_ok=True)
            part = self.path.with_suffix(".tmp")
            part.write_text(json.dumps(self.last, ensure_ascii=False, indent=1), encoding="utf-8")
            part.replace(self.path)
        except OSError as error:
            logging.warning("Vehicle | %s not saved: %s", self.path.name, error)  # remembered until the next restart
        return True


class VehicleNames:
    def __init__(self, roots):
        self.roots = [Path(r) for r in roots]
        self.names = {}     # record id as reported -> readable name, "" = unknown
        self.current = None  # record id of the vehicle V sits in
        self.last = None     # the last one V drove, for questions on foot
        self.on_drive = None  # gets the record id of the vehicle V drives
        self.lock = threading.Lock()

    def observe(self, payload):
        record = payload.get("record_id") if payload.get("mounted") is True else None
        self.current = record if isinstance(record, str) and record else None
        if not self.current:
            return
        if payload.get("role") == "driver":
            self.last = self.current
            if self.on_drive:
                self.on_drive(self.current)
        with self.lock:
            if self.current in self.names:
                return
            self.names[self.current] = "" if HASHED.search(self.current) else readable(self.current)
        threading.Thread(target=self._look_up, args=(self.current,), daemon=True).start()

    def _look_up(self, record):
        try:
            found = self.find(record)
            if found:
                self.names[record] = found
        except Exception:
            logging.exception("The vehicle name could not be looked up")
        logging.info("Vehicle | %s (%s)", self.names[record] or "unknown model", record)

    def find(self, record):
        hashed = HASHED.search(record)
        wanted = record.split(".")[-1]
        if not hashed and wanted.lower().startswith("v_"):
            return None  # a car of the base game; mods that merely tune it must not rename it

        def matches(name):
            if not hashed:
                return name == wanted
            full = f"Vehicle.{name}".encode()
            return len(full) == int(hashed[2], 16) and zlib.crc32(full) == int(hashed[1], 16)

        for root in self.roots:
            if not root.is_dir():
                continue
            for mod in [root, *sorted(p for p in root.iterdir() if p.is_dir())]:
                tweaks = mod / "r6" / "tweaks"
                if not tweaks.is_dir():
                    continue
                for path in tweaks.rglob("*"):
                    if path.suffix.lower() not in (".yaml", ".yml", ".tweak"):
                        continue
                    try:
                        text = path.read_text("utf-8", "replace")
                    except OSError:
                        continue
                    for name in RECORD.findall(text):
                        if matches(name):
                            return self._label(name, path.stem if mod == root else mod.name)
        return None

    @staticmethod
    def _label(name, source):
        if name.lower().startswith("v_"):
            return readable(name)
        source = re.sub(r"\s*[\(\[].*?[\)\]]", "", source).replace("_", " ")
        return " ".join("".join(c for c in source if c.isprintable()).split())[:60]

    def context_line(self):
        if self.current:
            name = self.names.get(self.current)
            return f'In a vehicle: "{name}".' if name else "In a vehicle. Model not identified."
        if self.last and self.names.get(self.last):
            return f'On foot. Last vehicle the operator drove: "{self.names[self.last]}".'
        return None
