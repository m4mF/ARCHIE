"""What anybody in Night City knows about its districts and its makes of vehicles (lore/places.json), and what A.R.C.H.I.E. has
already said something about by himself: once per playthrough for each large district and each of V's own vehicles (m4mF, 2027-01-02).
Asked, he tells as often as V likes, and of any place from anywhere."""

from difflib import SequenceMatcher
import json
import logging
import re
import threading

from garage import ABOUT_VEHICLES
from vehicles import HASHED, readable

# "What can you tell me about this district?", without its name
THIS_PLACE = re.compile(r"\b(distri[ck]ts?|bezirks?|viertels?|stadtteils?|stadtviertels?|gegend|neighbou?rhoods?|quarters?|part of (?:town|the city)|this (?:area|place))\b"
                        r"|\b(?:wo|where) (?:sind|are|bin|am) (?:wir|we|ich|i)\b", re.I)
ALIKE = 0.84       # so similar a word still is the name, for the speech recognition
TELL = ("If they ask what you know or think of {it}, tell them properly: four to six sentences, 50 to 90 words, in your own words and "
        "with a dry view of your own. This replaces the limit of two sentences. Begin with what matters most about it, not with a "
        "greeting. Use these facts, they are common knowledge in Night City, and add no names, numbers or events that are not here. Say "
        "nothing about jobs or about what awaits them{there}. If they ask about something else, leave all this out.")
NO_TALE = "\nFACTS you may use, common knowledge in Night City:\n"


class Firsts:
    """What he has said something about already, per playthrough and beyond a restart."""

    def __init__(self, path, playthrough=lambda: ""):
        self.path, self.playthrough, self.lock = path, playthrough, threading.Lock()
        try:
            told = json.loads(path.read_text(encoding="utf-8"))
            self.told = {str(name): {str(kind): [str(key) for key in keys] for kind, keys in kinds.items()} for name, kinds in told.items()}
        except (OSError, ValueError, AttributeError, TypeError):
            self.told = {}

    def new(self, kind, key):
        """False as well while it is not known yet which playthrough this is."""
        name = self.playthrough()
        with self.lock:
            return bool(name and key) and key not in self.told.get(name, {}).get(kind, ())

    def add(self, kind, key):
        self._change(kind, key, True)

    def forget(self, kind, key):
        self._change(kind, key, False)

    def _change(self, kind, key, there):
        name = self.playthrough()
        with self.lock:
            keys = self.told.setdefault(name, {}).setdefault(kind, []) if name else None
            if keys is None or (key in keys) == there:
                return
            keys.append(key) if there else keys.remove(key)
            try:
                self.path.parent.mkdir(exist_ok=True)
                part = self.path.with_suffix(".tmp")
                part.write_text(json.dumps(self.told, ensure_ascii=False, indent=1), encoding="utf-8")
                part.replace(self.path)
            except OSError as error:
                logging.warning("%s not saved: %s", self.path.name, error)  # remembered until the next restart


def vehicle_key(record):
    """Some models have a second record, e.g. for a job."""
    return ("" if HASHED.search(record) else readable(record)) or record


def _plain(text):
    return " ".join(re.findall(r"[^\W_]+", str(text).casefold()))


def _named(text, names):
    """Is one of these names in the text, also misheard?"""
    words = _plain(text).split()
    for name in map(_plain, names):
        size = len(name.split())
        for at in range(len(words) - size + 1):
            part = " ".join(words[at:at + size])
            if part == name or len(name) >= 6 and part[0] == name[0] and SequenceMatcher(None, part, name).ratio() >= ALIKE:
                return True
    return False


class Knowledge:
    def __init__(self, path):
        try:
            known = json.loads(path.read_text(encoding="utf-8"))
            self.places, self.makes = known["places"], known["makes"]
        except (OSError, ValueError, KeyError) as error:
            logging.warning("Places | %s", error)
            self.places, self.makes = {}, {}

    def _place(self, name):
        return next((title for title, place in self.places.items() if _plain(name) in map(_plain, (title, *place["names"]))), None)

    def _facts(self, titles):
        """Each with the district it belongs to, every one once."""
        out = []
        for title in titles:
            above = self.places[title].get("of")
            for one in (title, above):
                line = f"- {one}{f', part of {above}' if one == title and above else ''}: {self.places[one]['facts']}" if one else None
                if line and line not in out:
                    out.append(line)
        return "\n".join(out)

    def for_entering(self, path):
        """path: what the game calls the place, the large district first."""
        facts = self._facts(dict.fromkeys(filter(None, map(self._place, path))))
        return NO_TALE + facts if facts else ""

    def places_context(self, question, here=()):
        """Extra lines for the prompt if V speaks of a part of the city. here: where V is."""
        found = [title for title, place in self.places.items() if _named(question, place["names"])]
        if not found and THIS_PLACE.search(question):
            found = [title for title in map(self._place, reversed(here)) if title][:1]
        if not found:
            return ""
        logging.info("Places | asked about %s", ", ".join(found))
        return f"\n\nPLACES THE OPERATOR SPEAKS OF:\n{self._facts(found)}\n{TELL.format(it='one of them', there=' there')}"

    def make_of(self, label):
        """The facts on the maker of this vehicle, or ''"""
        return next((make["facts"] for title, make in self.makes.items() if _named(label, make["names"])), "")

    def for_ride(self, label):
        facts = self.make_of(label)
        return f"\nTheir vehicle: {label}." + (NO_TALE + facts if facts else "")

    def vehicles_context(self, question, current):
        """The same for a vehicle: one V names, or the one V sits in (current, a readable name or None)."""
        found = [make["facts"] for make in self.makes.values() if _named(question, make["names"])]
        if not found and current and ABOUT_VEHICLES.search(question):
            found = [f"{current}. {self.make_of(current)}"]
        if not found:
            return ""
        return "\n\nVEHICLES THE OPERATOR MAY MEAN:\n" + "\n".join(f"- {line}" for line in found) + "\n" + TELL.format(it="that vehicle", there="")
