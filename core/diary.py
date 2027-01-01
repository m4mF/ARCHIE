"""A small diary of what A.R.C.H.I.E. and V really went through together.

Kept in logs/diary.json on this PC. Only finished jobs and hard fights, as reported by
the game. It goes to the language model only when the talk turns to shared memories.
"""

import json
import logging
import re
import threading
import time

from telemetry import clean

TOPIC = re.compile(
    r"\bwei(ß|ss)t du noch\b|\berinner|\bremember|\bmemor(y|ies)\b|\b(gemeinsam|zusammen)\b.*\b(erlebt|gemacht|geschafft)\b"
    r"|\bwas (haben|hatten) wir\b|\bwhat (have|did) we\b|\b(letzte[rsn]?|last|previous) (auftrag|job|gig|kampf|fight)"
    r"|\btagebuch\b|\bdiary\b", re.I)
KEEP = 200
SHOWN_JOBS, SHOWN_FIGHTS = 12, 4
HARD_FIGHT = 25  # percent of health at the lowest point


class Diary:
    def __init__(self, path, playthrough=lambda: (None, True)):
        self.playthrough = playthrough  # entries of another one are not shown
        self.started = time.time()
        self.path, self.lock, self.entries = path, threading.Lock(), []
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            self.entries = [e for e in loaded if isinstance(e, dict) and isinstance(e.get("text"), str)][-KEEP:]
        except (OSError, ValueError, TypeError):
            pass

    def _add(self, entry):
        with self.lock:
            # A job finished again after loading an older save is still one job.
            entry = dict(entry, save=self.playthrough()[0])
            self.entries = [e for e in self.entries if not entry.get("job") or e.get("job") != entry["job"]
                            or e.get("save") != entry["save"]]
            self.entries = (self.entries + [dict(entry, at=int(time.time()))])[-KEEP:]
            try:
                self.path.parent.mkdir(exist_ok=True)
                part = self.path.with_suffix(".tmp")
                part.write_text(json.dumps(self.entries, ensure_ascii=False, indent=1), encoding="utf-8")
                part.replace(self.path)
            except OSError as error:
                logging.warning("Diary not saved: %s", error)

    def job(self, event, place):
        title = clean(event.get("title"))
        if title and event.get("state") in ("Succeeded", "Failed"):
            how = "completed" if event["state"] == "Succeeded" else "failed"
            self._add({"job": title, "text": f'Job "{title}" {how}' + (f", {place}." if place else ".")})

    def fight(self, fight, place):
        if fight.get("lowest", 100) >= HARD_FIGHT:
            return
        what = "Race with hostilities" if fight.get("setting") == "race" else "Fight"
        self._add({"text": f"{what}{f' in {place}' if place else ''}, survived with health down to "
                           f"{fight['lowest']} percent."})

    def context(self, question, everything=True):
        """everything=False: only what happened since the core was started."""
        if not TOPIC.search(question):
            return ""
        with self.lock:
            save, unnamed = self.playthrough()
            entries = [e for e in self.entries if (everything or e.get("at", 0) >= int(self.started))
                       and (save is None or e.get("save") == save or (unnamed and e.get("save") is None))]
        jobs = [e for e in entries if e.get("job")][-SHOWN_JOBS:]
        fights = [e for e in entries if not e.get("job")][-SHOWN_FIGHTS:]
        if not jobs and not fights:
            return "\n\nSHARED EXPERIENCES: none recorded yet. Do not invent any."
        lines = "\n".join(f"- {e['text']}" for e in sorted(jobs + fights, key=lambda e: e.get("at", 0)))
        return ("\n\nSHARED EXPERIENCES with the operator, oldest first. The record is incomplete. Mention one "
                f"or two that fit, and add no details that are not listed:\n{lines}")
