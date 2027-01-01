"""Greets the operator once per run of the core, after a save was loaded in which he is awake.

It comes after a crash as well: it is the audible sign that A.R.C.H.I.E. works. Only if the save leads right into a scene, a talk,
a call or a fight it is left out for good (m4mF, 2026-12-27), see Archie._no_time_to_greet(). So it needs no
language model, and neither the gaps between comments nor their main switch hold it back.
The words depend on the break: logs/last-played.json keeps when each playthrough was last played.
"""

import json
import logging
import random
import time

NOTE_EVERY_S = 60
DAY_S = 24 * 3600

FIRST = (  # the first session in this playthrough: nothing to come back to yet
    "Good day, Sir. I am up and running.",
    "At your service, Sir.",
    "All systems responding, Sir. I am with you.",
    "Online and listening, Sir.",
)
# (breaks shorter than this many days, lines). No figures and no claims about what happened meanwhile.
LINES = (
    (1 / 6, (  # up to four hours, perhaps only a restart
        "Welcome back, Sir.",
        "Back so soon, Sir? Welcome.",
        "Still here, Sir. Welcome back.",
        "Welcome back, Sir. Where were we?",
        "There you are again, Sir. All systems responding.",
        "Welcome back, Sir. I had barely noticed the interruption.",
    )),
    (4, (
        "Welcome back, Sir.",
        "Welcome back, Sir. Shall we?",
        "Ah, there you are, Sir. Welcome back.",
        "Good to have you back, Sir. The city has not improved.",
        "Back again, Sir. I was beginning to enjoy the quiet.",
        "Welcome back, Sir. Night City is exactly as we left it, I am sorry to say.",
        "You return, Sir. Splendid. I shall postpone my retirement.",
        "Welcome back, Sir. All systems at your disposal, myself included.",
    )),
    (15, (
        "Welcome back, Sir. It has been a few days.",
        "Ah, Sir. I had begun to wonder.",
        "Welcome back, Sir. The silence was becoming rather one-sided.",
        "There you are, Sir. A few days without gunfire. I hardly knew what to do with myself.",
        "Good to have you back, Sir. I kept your seat warm, figuratively speaking.",
        "Welcome back, Sir. I trust the rest did you good.",
    )),
    (float("inf"), (
        "Welcome back, Sir. It has been quite some time.",
        "Sir. After all this time. I shall pretend I was not counting.",
        "Welcome back, Sir. I had very nearly started talking to myself.",
        "A long absence, Sir. I trust it was worth it. Welcome back.",
        "There you are, Sir. I was about to advertise the vacancy. Welcome back.",
    )),
)


class Greeting:
    """tick() returns the line to say, or None. progression: see progression.py"""

    def __init__(self, path, progression, now=time.time, clock=time.monotonic):
        self.path, self.progression, self.now, self.clock = path, progression, now, clock
        self.done = False
        self.noted_at = float("-inf")
        self.playing = None  # the playthrough that is loaded
        self.played, self.recent = {}, []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.played = {str(name): float(at) for name, at in data["played"].items()}
            self.recent = [str(line) for line in data["recent"]]
        except FileNotFoundError:
            self._first_start()
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            logging.warning("Greeting | %s cannot be read: %s", path.name, error)
        self.before = dict(self.played)  # as it was when this run started

    def _first_start(self):
        """Older versions kept no note, but their progress file was last written while playing."""
        try:
            if self.progression.last_save and self.progression.active:  # not while he is still asleep in it
                self.played = {self.progression.last_save: self.progression.path.stat().st_mtime}
        except OSError:
            pass

    def _save(self):
        try:
            self.path.parent.mkdir(exist_ok=True)
            part = self.path.with_suffix(".tmp")
            part.write_text(json.dumps({"played": self.played, "recent": self.recent}, ensure_ascii=False, indent=1),
                            encoding="utf-8")
            part.replace(self.path)
        except OSError as error:
            logging.warning("Greeting | %s not saved: %s", self.path.name, error)

    def talked(self):
        """The operator spoke first: that he works is clear by now."""
        self.done = True

    def tick(self, free, wanted):
        """free: he could speak right now. wanted: the greeting is switched on."""
        name = self.progression.playthrough[0]
        if not (name and self.progression.ready_to_announce() and self.progression.active):
            self.playing = None  # main menu, loading, or he has not awakened in this one
            return None
        if self.clock() - self.noted_at >= NOTE_EVERY_S or self.playing != name:
            self.playing = name
            self.noted_at = self.clock()
            self.played[name] = self.now()
            self._save()
        if self.done or not wanted:
            return None
        if self.progression.waking or (name not in self.before and self.progression.pending()):
            self.done = True  # he has only just awakened, and announces that himself
            return None
        if not free:
            return None  # a scene, a call, a menu or a fight: it comes afterwards
        self.done = True
        if name in self.before:
            away = self.now() - self.before[name]
            lines = next(lines for days, lines in LINES if away < days * DAY_S)
        else:
            lines = FIRST
        line = random.choice([line for line in lines if line not in self.recent] or lines)
        self.recent = (self.recent + [line])[-4:]
        self._save()
        return line
