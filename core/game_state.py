"""Reads the prototype's CET event file (shard-events.jsonl) for live context.

Only what V can see goes into the context: Quickhack RAM and opened shard titles.
"""

import json
import logging
from pathlib import Path
import threading
import time

from quiet_scenes import FLASHBACK_JOBS
from telemetry import clean
from text_tools import plain_text

class GameState:
    talk, talk_since = 0, None  # from mod version 26 on: 0 = nobody talks, 1 = somebody nearby, 2 = V is part of it
    passing = None           # from mod version 40 on: who drops a passing remark at the wheel. No conversation, for the log only
    flashback_at = 0.0       # when the mod last reported that V is Johnny, from mod version 45 on
    johnny_speaks, on_talk = False, None  # from mod version 33 on. on_talk() is called on every report

    def __init__(self, event_files, facts=None, allows=lambda function: True):
        self.allows = allows     # which functions are restored, see progression.py
        self.facts = facts  # live DeepBide telemetry, see telemetry.py
        self.candidates = [Path(p) for p in event_files if p]
        self.path = None
        self.ram = None
        self.ram_at = 0.0
        self.ram_logged = False
        self.scene = (None, None)  # (scene tier, phone call), mod version 2
        self.on_event = None     # gets (kind, event) for jobs, defeats and shards
        self.telemetry_seen = False
        self.last_shard = None
        self.kinds_logged = set()
        self.offset = None
        self.stop = threading.Event()
        self._pick()
        if self.path is None:
            logging.info("Game events | no event file found, A.R.C.H.I.E. has no live context.")
        threading.Thread(target=self._run, daemon=True).start()

    def _pick(self):
        """Use the event file that was written most recently (CyberVision or Steam install)."""
        best, best_time = None, -1.0
        for path in self.candidates:
            try:
                written = path.stat().st_mtime
            except OSError:
                continue
            if written > best_time:
                best, best_time = path, written
        if best is None:
            best = next((p for p in self.candidates if p.parent.is_dir()), None)
        if best != self.path:
            self.path, self.offset = best, None
            if best:
                logging.info("Game events | %s", best)

    def ram_status(self):
        if self.path is None:
            return "no event file found"
        if not self.ram:
            return f"no RAM value in {self.path.name} since the start; is the game running?"
        if not self.in_world():
            return "no save loaded"
        return f"last RAM value {time.time() - self.ram_at:.0f} s ago"

    def _run(self):
        ticks = 0
        while not self.stop.wait(0.1):  # he has to fall silent at once when Johnny speaks
            ticks += 1
            self.in_world()
            if ticks % 100 == 0:
                self._pick()
            if self.path is None:
                continue
            try:
                size = self.path.stat().st_size
            except OSError:
                continue
            if self.offset is None or size < self.offset:
                # Start at the end: old lines from earlier sessions are not live data.
                self.offset = size if self.offset is None else 0
            if size == self.offset:
                continue
            try:
                with self.path.open("rb") as stream:
                    stream.seek(self.offset)
                    data = stream.read(size - self.offset)
            except OSError:
                continue
            complete = data.rfind(b"\n") + 1
            self.offset += complete
            for line in data[:complete].splitlines():
                self._handle(line)

    def _handle(self, line):
        try:
            event = json.loads(line.decode("utf-8", "replace"))
        except ValueError:
            return
        if not isinstance(event, dict):
            return
        if event.get("kind") == "FLASHBACK":
            sampled = event.get("sampled_at")
            if isinstance(sampled, (int, float)) and time.time() - sampled < 10:
                self.flashback_at = time.time()
                if self.on_talk:
                    self.on_talk()  # he falls silent at once
        elif event.get("kind") == "QUICKHACK_RAM":
            cur, mx = event.get("current"), event.get("maximum")
            if type(cur) is int and type(mx) is int and mx >= 0:  # 0 = V has no cyberdeck, only the scene counts (mod version 54)
                sampled = event.get("sampled_at")
                if isinstance(sampled, (int, float)) and time.time() - sampled > 10:
                    return  # stale sample
                self.ram, self.ram_at = (cur, mx) if mx else None, time.time()
                self.scene = (event.get("scene_tier"), event.get("phone_call"))
                self._johnny(event.get("johnny"))
                self._talk(event.get("talking"))
                if event.get("passing") != self.passing:
                    self.passing = event.get("passing")
                    if self.passing:
                        logging.info("Conversation | only a passing remark at the wheel (%s), he may go on", clean(str(self.passing)))
                if self.on_talk:
                    self.on_talk()
                if self.ram and not self.ram_logged and self.in_world():
                    self.ram_logged = True
                    logging.info("Game events | RAM values arrive (%d of %d)", cur, mx)
        elif event.get("kind") in ("SHARD_POPUP", "SHARD_SELECTED") and isinstance(event.get("title"), str):
            text = event.get("text")
            self.last_shard = {"title": event["title"][:120], "crypted": event.get("crypted") is True,
                               "text": text if isinstance(text, str) else ""}
            self._forward(event)
        elif event.get("kind") in ("JOB", "OWN_JOB", "NCPD_DONE", "DEFEATED", "WRECKED", "PROGRESS", "AWAKENING", "LANDFILL", "KEYS", "SETTINGS", "SERVER", "BOOK", "JOHNNY_TALK", "LANGUAGE", "CHOICES"):
            sampled = event.get("sampled_at")
            if isinstance(sampled, (int, float)) and time.time() - sampled < 10:
                self._forward(event)

    def _forward(self, event):
        if event["kind"] not in self.kinds_logged:
            self.kinds_logged.add(event["kind"])
            logging.info("Game events | first message: %s", event["kind"])
        if self.on_event:
            self.on_event(event["kind"], event)

    def _talk(self, level):
        level = level if type(level) is int and 0 <= level <= 2 else 0
        if level and not self.talk:
            self.talk_since = time.time()
        if level > self.talk:
            logging.info("Conversation | %s (scene tier %s, phone call %s)",
                         "V is talking to somebody" if level == 2 else "somebody nearby speaks", *self.scene)
        elif self.talk and not level:
            logging.info("Conversation | over after %.0f s", time.time() - self.talk_since)
        self.talk = level

    def _johnny(self, kind):
        """kind: the type of his line in the game, for the log."""
        speaks = isinstance(kind, str)
        if speaks != self.johnny_speaks:
            logging.info("Conversation | Johnny %s", f"speaks ({clean(kind) or 'no type'})" if speaks else "is done")
        self.johnny_speaks = speaks

    def flashback(self):
        """V is living through a memory of Johnny's. It lasts until the mod reports V's own quickhack RAM again: Johnny has
        none, so an older mod reports nothing at all there. Then the tracked job tells."""
        if self.flashback_at > self.ram_at:
            return time.time() - self.flashback_at < 8 or self.in_world()
        return (time.time() - self.ram_at >= 8 and self.facts is not None and self.in_world()
                and bool(FLASHBACK_JOBS.search(clean(self.facts.get("ACTIVE_QUEST").get("quest_title")))))

    def johnny(self):
        """Johnny speaks, to V or just a comment: not a word then."""
        return self.johnny_speaks and time.time() - self.ram_at < 8

    def conversation(self):
        """2 = V is in a scene, on the phone or part of a conversation, 1 = somebody nearby speaks, 0 = neither."""
        return 2 if self.in_story() or self.johnny() else self.talk if time.time() - self.ram_at < 8 else 0

    def in_call(self):
        return time.time() - self.ram_at < 8 and self.scene[1] is True

    def open_call(self):
        """The line is open, but right now nobody speaks and V can walk about, as on the way through the mall with
        Placide on the phone."""
        return self.in_call() and self.scene[0] in (1, 2) and not self.talk and not self.johnny_speaks

    def in_story(self):
        """V is held in a scene or on the phone. False if the mod does not report it."""
        tier, call = self.scene if time.time() - self.ram_at < 8 else (None, None)
        return call is True or (type(tier) is int and 3 <= tier <= 5)

    def in_free_roam(self, at_home=False):
        """True only if the mod says so right now: no scene, no phone call. at_home: tier 2 will do as well.
        The game keeps V in it in the apartment, but also while V walks along with someone who talks."""
        return time.time() - self.ram_at < 8 and self.scene[0] in ((1, 2) if at_home else (1,)) and self.scene[1] is False and not self.talk

    def in_world(self):
        """False in the main menu and while loading: the RAM probe then reads a
        placeholder figure (e.g. 0 of 7), not V. Telemetry reports health only for
        a loaded save. Without DeepBide we cannot tell, so the value counts."""
        if self.facts and self.facts.connected:
            self.telemetry_seen = True
        return not self.telemetry_seen or (self.facts.connected and self.facts.health() is not None)

    def fresh_ram(self):
        return self.ram if self.ram and self.in_world() and time.time() - self.ram_at < 8 else None

    def context_block(self):
        lines = self.facts.context_lines(self.allows) if self.facts else []
        if self.allows("quickhack_ram"):
            ram = self.fresh_ram()
            lines.append(f"Quickhack RAM: {ram[0]} of {ram[1]} available." if ram
                         else "Quickhack RAM: no current reading.")
        if self.last_shard and self.allows("shard"):
            shard = self.last_shard
            line = f'Last shard V opened: "{shard["title"]}"'
            if shard["crypted"]:
                line += " (still encrypted, content unknown)."
            elif shard["text"]:
                line += f', it begins: "{clean(plain_text(shard["text"]), 500)}"'
            else:
                line += " (content unknown)."
            lines.append(line)
        return "\n".join(lines)
