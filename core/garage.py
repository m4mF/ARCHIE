"""The vehicles V owns, for questions like "which car should I take next?".

The game mod (version 4) writes the list of the game's own vehicle menu to
vehicles.json next to the event file. It goes to the language model only with a
question about vehicles, never with spontaneous remarks.
"""

import json
import logging
import random
import re
import threading
import time
import zlib

from telemetry import clean
from vehicles import HASHED, readable

ABOUT_VEHICLES = re.compile(
    r"\b(autos?|wagens?|fahrzeuge?[ns]?|karren?|schlitten|flitzer|motorr(a|ä)d(er)?|garage|fuhrpark|vorpark"
    r"|cars?|vehicles?|rides?|bikes?|motorcycles?|garage|drive|fahren|fahre)\b|\bfahrzeug", re.I)
FOLLOW_UP_S = 90       # "something else, please" still belongs to the last vehicle question
MAX_LISTED = 250
RECENT = 5
LOOK_UPS = 25          # nameless vehicles searched in the mod folders

RULES = """The list is everything the operator owns, in random order. If they ask what to drive, name exactly
one vehicle from it in natural words and give a short dry reason, fitting the tracked job, objective or
location if one of them suggests something. Never suggest or mention owning a vehicle that is not on the
list, and never one they drove recently unless they ask for it. You cannot summon it for them."""


class Garage:
    def __init__(self, event_files, names, recent_path):
        self.paths = [p.with_name("vehicles.json") for p in event_files]
        self.names, self.recent_path = names, recent_path
        self.stamp = None
        self.vehicles = []       # {"id", "label"}
        self.asked_at = float("-inf")
        self.lock = threading.Lock()
        try:
            self.recent = [r for r in json.loads(recent_path.read_text(encoding="utf-8"))
                           if isinstance(r, str)][:RECENT]
        except (OSError, ValueError, TypeError):
            self.recent = []

    def drove(self, record):
        """Record id of the vehicle V drives now, newest first in self.recent."""
        with self.lock:
            if not record or self.recent[:1] == [record]:
                return
            self.recent = [record, *(r for r in self.recent if r != record)][:RECENT]
            try:
                self.recent_path.parent.mkdir(exist_ok=True)
                self.recent_path.write_text(json.dumps(self.recent), encoding="utf-8")
            except OSError:
                pass  # remembered until the next restart

    def label(self, record):
        """What the game calls this vehicle if V owns it, otherwise None. "" = owned, but without a name."""
        self.refresh()
        hashed = HASHED.search(record or "")
        for vehicle in self.vehicles:
            name = vehicle["id"].encode()
            if record == vehicle["id"] or hashed and len(name) == int(hashed[2], 16) and zlib.crc32(name) == int(hashed[1], 16):
                return vehicle["label"]
        return None

    def refresh(self):
        """Read the list again if the mod wrote a new one."""
        newest = None
        for path in self.paths:
            try:
                stamp = (path.stat().st_mtime_ns, path)
            except OSError:
                continue
            newest = max(newest, stamp) if newest else stamp
        if newest is None or newest == self.stamp:
            return
        try:
            listed = json.loads(newest[1].read_bytes().decode("utf-8", "replace"))["vehicles"]
            vehicles = [self._vehicle(v) for v in listed if isinstance(v, dict)]
        except (OSError, ValueError, KeyError, TypeError):
            return  # caught in the middle of writing: next time
        self.stamp, self.vehicles = newest, vehicles
        nameless = [v for v in vehicles if not v["label"]]
        logging.info("Garage | %d vehicles, %d of them without a name", len(vehicles), len(nameless))
        if nameless:
            threading.Thread(target=self._look_up, args=(nameless[:LOOK_UPS],), daemon=True).start()

    @staticmethod
    def _vehicle(entry):
        record, name = clean(entry.get("id")), clean(entry.get("name"), 60)
        make = clean(entry.get("make"), 30)
        if name.startswith("LocKey"):
            name = ""
        if name and make and make.lower() not in name.lower() and make.lower() != "invalid":
            name = f"{make} {name}"
        if name and entry.get("type") == "Bike":
            name += " (motorcycle)"
        return {"id": record, "label": name}

    def _look_up(self, nameless):
        for vehicle in nameless:
            try:
                label = self.names.find(vehicle["id"])
            except Exception:
                logging.exception("The vehicle name could not be looked up")
                return
            if not label and not HASHED.search(vehicle["id"]):
                label = readable(vehicle["id"])
            vehicle["label"] = label or ""

    def context(self, question):
        """Extra lines for the prompt, or '' if the question is not about vehicles."""
        now = time.monotonic()
        if ABOUT_VEHICLES.search(question):
            self.asked_at = now
        elif now - self.asked_at > FOLLOW_UP_S:
            return ""
        self.refresh()
        labels = {v["label"] for v in self.vehicles if v["label"]}
        if not labels:
            return "\nOwned vehicles: no data. Never guess which vehicles the operator owns."
        with self.lock:
            recent = list(self.recent)
        by_id = {v["id"]: v["label"] for v in self.vehicles}
        driven = [by_id[r] for r in recent if by_id.get(r)]
        listed = sorted(labels)
        random.shuffle(listed)  # models favour the start of a list
        part = f" (a selection of {MAX_LISTED})" if len(listed) > MAX_LISTED else ""
        text = f"\nOWNED VEHICLES, {len(listed)} models{part}: {'; '.join(listed[:MAX_LISTED])}."
        if driven:
            text += f"\nDriven recently, newest first: {'; '.join(driven)}."
        return f"{text}\n{RULES}"
