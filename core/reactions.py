"""Decides when A.R.C.H.I.E. speaks without being asked.

Every kind of remark can be switched off or made rarer on its own in
reactions.json, see KINDS. Nothing is said in menus, loading screens, story
scenes or phone calls, except the health warning. Only things V can see anyway
(health bar, combat, map, journal popups) are used.
"""

import json
import logging
import re
import threading
import time

from quiet_scenes import FLASHBACK_JOBS, QuietScenes
from telemetry import clean, district_path

# kind: (default seconds between two remarks of this kind, 0 = every time;
#        wait before speaking; dropped if it could not be said within; priority)
KINDS = {
    "job_failed":   (0, 3, 90, 9),
    "job_done":     (0, 3, 90, 8),
    "ncpd_done":    (0, 3, 60, 7),
    "iconic":       (0, 1, 240, 6),   # may have to wait for the end of a fight
    "mind_words":   (0, 1, 60, 6),  # just before a conversation in which a wrong answer can cost a later job
    "shard":        (0, 1, 120, 3),   # only the evidence of a scanner job (m4mF, 2026-12-28); any other one when asked
    "district":     (0, 6, 120, 2),   # only once each, see ONCE
    "vehicle":      (0, 3, 120, 2),
    "own_job":      (0, 25, 600, -1),  # a quest about himself: after everything else, also after his memories
}
# New jobs of the game and new objectives get no remark (m4mF, 2026-12-27): that breaks the immersion. Asked, he knows them.
# The goals of A.R.C.H.I.E.'s own quests (archie-quests/texts.py) do not count as part of a story job. He announces the memory that ends one,
# and mentions the next one after it: own_job, whose 25 s are the time the core takes to notice a memory.
OWN_GOALS = re.compile(r'^(Let A\.R\.C\.H\.I\.E\. look at the test recording\.|Finish the job ".+"\.|Give A\.R\.C\.H\.I\.E\. a moment\b.*|Leave Megabuilding H10\.|Use a DataTerm to update A\.R\.C\.H\.I\.E\..s city data\.|Use the DataTerm outside your apartment\.|Leave your apartment\.|Step out of the hotel\.|Sleep in your apartment in Megabuilding H10\.|'
                       r"Answer the unknown message\.|Wait for the process\b.*|Help the process\b.*|"
                       # the same in the German game, see texts_de.py of the quests
                       r'Lass A\.R\.C\.H\.I\.E\. die Testaufnahme ansehen\.|Schließe den Auftrag ".+" ab\.|Gib A\.R\.C\.H\.I\.E\. einen Moment\b.*|Verlasse das Megagebäude H10\.|'
                       r"Benutze das Datenterminal vor deinem Apartment\.|Verlasse dein Apartment\.|Geh vor das Hotel\.|Schlafe in deinem Apartment im Megagebäude H10\.|"
                       r"Beantworte die unbekannte Nachricht\.|Warte, bis sich der Prozess\b.*|Hilf dem Prozess\b.*)$")
# The mod reports only that there is something, see iconics.lua: he must not know what it is.
FIND = ("The operator has reached a place their job led them to, and your sensors recognise something special in the "
        "vicinity: a rare, one-of-a-kind item. Tell them that there is something special nearby and that it is worth "
        "keeping their eyes open. You do not know what it is, where exactly it is or who has it, so do not guess, and "
        "do not call it a weapon.")
# The objectives with which a conversation begins, in the English and the German game.
CONVERSATION = re.compile(r"\W*(?:(?:talk|speak) (?:to|with)|discuss|confront|(?:sprich|rede|sprechen|reden)\b.* mit"
                          r"|unterhalte? dich|besprich|konfrontiere?)\b", re.I)
# Reports on fights and takedowns are not given while the tracked job tells a story. What stays: the health warning, the advice to mind the answers, the
# special finds, gigs and scanner jobs that end, another district, the vehicle, and the report on a race.
STORY_TYPES = {"MainQuest", "SideQuest", "MinorQuest"}
SCANNER_DONE = ("job_done", "ncpd_done")  # may wait for the evidence shard, see _hold_for_shard
SHARD_BEFORE_S = 5    # a shard opened this long before the end of the job was already the evidence
AFTER_SHARD_S = 300   # the job is still acknowledged this long after its shard, which may be read aloud
TO_DO = {"own_job", "mind_words"}  # about what comes next
ONCE = ("district", "vehicle")  # once per playthrough for each district and each vehicle of V's own, otherwise only when asked (m4mF, 2027-01-02)
PASSING = ONCE  # dropped while he has something longer to say (m4mF, 2026-12-27)
ALWAYS = ("job_failed", "job_done", "ncpd_done")  # not held back by min_gap_s
DEFAULTS = {
    "enabled": True,
    "combat_end": True,          # report after a fight
    "stealth_end": True,         # report after takedowns that never led to a fight
    "report_min_down": 6,        # neither of them with fewer opponents (m4mF, 2027-01-02). A race always gets its report
    "low_health": True,
    "welcome_back": True,        # greeting after loading, once per run, see greeting.py
    "quiet_story_jobs": True,    # only the essentials while V follows a job with a story, reports only outside of it
    "quiet_scenes": True,        # no remarks in certain story scenes, see quiet_scenes.py
    "johnny": True,              # his thoughts after a conversation between V and Johnny, see johnny.py
    "shard_auto_read": False,    # read every shard aloud at once
    "ncpd_shard_wait_s": 20,     # after a scanner job, wait this long for its shard to be opened, 0 = do not wait
    "min_gap_s": 15,             # between two remarks of any kind
    "low_health_percent": 50,    # warn below this
    "low_health_rearm_percent": 70,  # warn again only after healing to this
    "low_health_cooldown_s": 30,
    "combat_min_s": 3,           # ignore shorter blips of the combat state
    "combat_settle_s": 4,        # out of combat this long before the fight counts as over
    "report_wait_s": 30,         # a report waits this long for a menu or a conversation to end
    "stealth_settle_s": 25,      # this long without another takedown before the stealth report
}
DEFAULTS.update({kind: values[0] for kind, values in KINDS.items() if kind != "shard"})
JOB_NAMES = {"MainQuest": "main job", "StreetStory": "gig", "Contract": "police contract",
             "CyberPsycho": "cyberpsycho hunt", "VehicleQuest": "vehicle purchase",
             "ApartmentQuest": "apartment purchase", "CourierQuest": "courier job",
             "CourierSideQuest": "courier job"}


# The game has no "race" signal, only the wording of the objective. The way to a race and the
# talk after it do not count.
RACE_OVER = re.compile(r"\b(talk|speak|head|go|get in|return|leave|meet|qualifying|sprich|fahr zu)\b", re.I)
RACE_ON = re.compile(r"\brac(e|es|ing)\b|\bfinish line\b|\brennen\b|\bziellinie\b", re.I)
RACE_MAX_S = 900
WRECK_KEEP_S = 40  # a vehicle blown up this long before a fight still belongs to it


class SettingsFile:
    """A JSON file that is read again whenever it changes, so no restart is needed."""

    def __init__(self, path, base=None):
        self.path, self.base = path, dict(base or {})
        self.stamp = None

    def changed(self):
        """New settings, or None if nothing changed."""
        try:
            stamp = self.path.stat().st_mtime_ns if self.path.is_file() else 0
            if stamp == self.stamp:
                return None
            self.stamp = stamp
            loaded = json.loads(self.path.read_text(encoding="utf-8-sig")) if stamp else {}
            if not isinstance(loaded, dict):
                raise ValueError("not a JSON object")
        except (OSError, ValueError) as error:
            logging.warning("%s cannot be read, the previous values stay: %s", self.path.name, error)
            return None
        return dict(self.base, **loaded)


class Reactor:
    """observe() gets telemetry and mod events, tick() runs a few times per second.

    warn() speaks a prepared line at once, report(fight) sums up a fight, remark(kind, event)
    asks the language model for one sentence; kind is "evidence" for the shard of a scanner job. All return False if they cannot speak now.
    story() is True while V is in a scene or on the phone. allows(kind) is False for kinds
    that are not restored yet. waking() is True until he has said his first words: he makes no
    remarks, and those that must not get lost come after them. recalling() is True while a
    memory waits to be announced. settling() is True until his awakening is over: not a word about what V has to do.
    talking() is True while somebody speaks, also outside of scenes: he does not begin to speak then, except in a fight.
    johnny() is True while Johnny speaks: he does not begin then, not even in a fight.
    is_new(kind, key) is True if he has never said anything about that district or vehicle of V's (ONCE), remember(kind, key) is
    called once he has. fought(fight) gets every fight that is no race, whether he reports it or not.
    story_job(title) is True for jobs that tell a story: he keeps to the essentials while V follows one.
    sensitive(title) is True for jobs in which V should mind the answers in conversations.
    """

    def __init__(self, facts, warn, report, remark, settings=None, clock=time.monotonic,
                 story=lambda: False, read_shard=lambda: None, allows=lambda function: True, waking=lambda: False,
                 recalling=lambda: False, settling=lambda: False, sensitive=lambda title: False,
                 talking=lambda: False, johnny=lambda: False, absorbed=lambda: False,
                 story_job=lambda title: False, flashback=lambda: False, is_new=lambda kind, key: True,
                 remember=lambda kind, key: None, fought=lambda fight: None):
        self.facts, self.warn, self.report, self.remark = facts, warn, report, remark
        self.clock, self.story, self.read_shard = clock, story, read_shard
        self.waking, self.recalling, self.settling = waking, recalling, settling
        self.allows = allows  # which functions are restored, see progression.py
        self.lock = threading.RLock()
        self.scenes = QuietScenes(facts, clock)  # survives a loading screen, unlike the rest
        self.configure(settings)
        self.last_remark = self.last_warning = float("-inf")
        self.last_kind = {}
        self.finds_mentioned = set()  # the same for something special near an objective
        self.sensitive, self.talking = sensitive, talking
        self.johnny, self.story_job = johnny, story_job
        self.flashback = flashback  # V is Johnny in a memory: not a word, and nothing of it is noted
        self.is_new, self.remember, self.fought = is_new, remember, fought
        self.absorbed = absorbed  # he has something longer to say, see johnny.py
        self.story_titles = set()  # jobs the game itself reported as main or side jobs
        self.minded = set()       # the same for the advice to mind the answers, by title of the job
        self._reset()

    def configure(self, settings=None):
        self.s = dict(DEFAULTS, **(settings or {}))

    def silent(self):
        """True in a story scene in which only direct questions are answered, or in a flashback."""
        return self.flashback() or self.scenes.active and bool(self.s["quiet_scenes"])

    def again(self, kind, event, since):
        """A remark that must not get lost was interrupted: say it at the next opportunity.
        since: when it was handed out. Nothing survives a loading screen."""
        with self.lock:
            now = self.clock()
            if since < self.reset_at or self.silent():
                return
            slot = "shard" if kind == "evidence" else kind
            if slot not in self.waiting:
                self.waiting[slot] = (event, now + 1, now + AFTER_SHARD_S)
                self.evidence = self.evidence or kind == "evidence"

    def _reset(self):
        self.reset_at = self.clock()
        self.fight_start = self.fight_quiet = None
        self.lowest = 100.0
        self.lost = 0.0          # health lost over the whole fight, in percent of the bar
        self.last_percent = None
        self.pending = None      # (fight, since when) waiting to be reported
        self.health_armed = True
        self.defeats = []        # (when, how, id) not reported yet, with or without a fight
        self.wrecks = []         # (when, ids of the people inside or None): vehicles V blew up
        self.inside = set()      # those people, they count with their vehicle
        self.find = None         # where the special something waiting to be mentioned is
        self.own_job = None      # title of the quest about him that came up last
        self.own_open = None     # (title, since when) while it is open
        self.waiting = {}        # kind -> (event, ready at, expires at)
        self.shard_at = float("-inf")  # when the last shard was opened
        self.shard_title = None  # its title, None if it is being read aloud anyway
        self.shard_wait = None   # a scanner job is done, its shard may be opened until then
        self.evidence = False    # the waiting shard remark belongs to that job and goes first
        self.district = self.vehicle = self.objective = self.quest = None  # None = not known yet
        self.driving = None      # record id of the vehicle V drives
        self.telling = {}        # kind of ONCE -> what he is about to speak of
        self.race_since = None   # an objective about a running race came up
        self.ride_s = 0.0        # how long V sat in a vehicle during this fight
        self.fight_race = False
        self.race = None         # all fights of the running race, reported once at its end
        self.last_tick = None

    def _in_menu(self):
        menu = self.facts.get("MENU_STATE")
        return menu.get("is_menu") is True or menu.get("is_loading") is True

    def _percent(self):
        health = self.facts.health()
        return health[0] / health[1] * 100 if health else None

    def _gap(self, kind):
        """Seconds between remarks of this kind, or None if switched off."""
        if kind == "shard":  # no setting of its own any more, it belongs to the scanner job
            return 0 if self.allows(kind) else None
        value = self.s.get(kind) if self.allows(kind) else None
        if kind in ONCE:  # on or off. A number comes from before 0.81a, when these had a distance
            return None if value is None or value is False else 0
        if value is True:
            return KINDS[kind][0]
        if value is None or value is False or not isinstance(value, (int, float)):
            return None
        return max(0, value)

    def _on(self, kind):
        return self.s[kind] is not False and self.s[kind] is not None and self.allows(kind)

    def _subject(self, kind):
        return self.district if kind == "district" else self.driving

    def said_once(self, kind):
        """He really speaks of it now: never again by himself. Until then the next visit or ride is as good as the first."""
        with self.lock:
            key = self.telling.pop(kind, None)
        if key:
            self.remember(kind, key)

    def _many(self, fight):
        return fight["down"] + fight["wrecked"] >= max(1, self.s["report_min_down"])

    def _report_due(self, kind, now):
        """A report may have a minimum distance as well: true or 0 = every time."""
        gap = self.s[kind]
        return gap is True or not isinstance(gap, (int, float)) or now - self.last_kind.get(kind, float("-inf")) >= gap

    def peaceful(self, certain=True, open_call=False):
        """No menu, fight, scene or race right now. Unknown does not count, unless certain is False:
        then it is enough that nothing of the kind was reported. open_call: V is on the phone, but nobody speaks,
        see GameState.open_call(). That does not count as a scene then."""
        with self.lock:
            if self.silent():
                return False
            if not certain:
                return not (self._in_menu() or self.facts.get("COMBAT_STATE").get("in_combat") is True
                            or self.fight_start is not None or self.story() or self.talking()
                            or self._racing(self.clock()))
            return (self.facts.get("MENU_STATE").get("is_menu") is False and not self._in_menu()
                    and self.facts.get("COMBAT_STATE").get("in_combat") is False and self.fight_start is None
                    and self._percent() is not None and (open_call or not self.story() and not self.talking())
                    and not self._racing(self.clock()))

    def calm(self, seconds):
        """Peaceful, and nothing said or waiting to be said for a while."""
        with self.lock:
            return (self.peaceful() and not (self.pending or self.defeats or self.waiting.keys() - {"own_job"})
                    and self.clock() - self.last_remark >= seconds)

    def spoke(self):
        """Something else was said: keep the usual gap to the next remark."""
        with self.lock:
            self.last_remark = self.clock()

    def _queue(self, kind, event, now):
        if self._gap(kind) is not None:
            _, delay, lifetime, _ = KINDS[kind]
            self.waiting[kind] = (event, now + delay, now + delay + lifetime)

    def observe(self, kind, payload):
        with self.lock:
            now = self.clock()
            if kind in ("CONNECTED", "DISCONNECTED") or (
                    kind == "MENU_STATE" and payload.get("is_loading") is True):
                self._reset()
                self.scenes.loading()
            elif self.flashback():
                self._reset()
            elif kind == "COMBAT_STATE":
                self._combat(payload.get("in_combat"), now)
            elif kind == "PLAYER_LIFE_STATE":
                self._health(payload, now)
            elif kind == "CURRENT_DISTRICT":
                # Where V already is after loading is not news, neither is the current car or goal.
                self._district(district_path(payload), now)
            elif kind == "VEHICLE_STATE":
                mounted, before = payload.get("mounted") is True, self.vehicle
                self.vehicle = mounted
                self._driving(payload if mounted else {}, before is not None, now)
                if not mounted:
                    self.waiting.pop("vehicle", None)
            elif kind == "ACTIVE_OBJECTIVE":
                text, before = clean(payload.get("objective_text")), self.objective
                self.scenes.journal(text, raced=self.race_since is not None)
                self.objective = text
                if RACE_OVER.search(text):
                    self.race_since = None
                elif RACE_ON.search(text):
                    self.race_since = now
                if text and before is not None and text != before:
                    self._mind_words(now, True)
            elif kind == "ACTIVE_QUEST":
                self.scenes.journal(self.objective or "", raced=False)
                self._mind_words(now, False)
            elif kind == "SHARD_POPUP":
                title = clean(payload.get("title"))
                self.shard_at, self.shard_title = now, title if title and not title.startswith("<") else None
                evidence = self._shard_of_job(now)
                if self.s["enabled"] and self.s["shard_auto_read"] and payload.get("text") \
                        and self.allows("shard_read") and not (self.silent() or self.waking()):
                    self.shard_title = None
                    self.read_shard()
                elif evidence:
                    self._remark_on_evidence(now)
            elif kind == "DEFEATED":
                if payload.get("bystander") is not True:
                    self.defeats.append((now, payload.get("how"), payload.get("id")))
                    self._note_in_race(now)
            elif kind == "WRECKED":
                if payload.get("own") is not True:
                    people = payload.get("occupants")
                    self.wrecks.append((now, set(people.split()) if isinstance(people, str) else None))
                    self._note_in_race(now)
            elif kind == "JOB":
                self._job(payload, now)
            elif kind == "OWN_JOB":
                self._own_job(clean(payload.get("title")), payload.get("state"), now)
            elif kind == "ICONIC":
                spot = payload.get("spot")
                if isinstance(spot, str) and spot not in self.finds_mentioned:
                    self.find = spot
                    self._queue("iconic", FIND, now)
            elif kind == "NCPD_DONE":
                if "job_done" not in self.waiting:  # the same job may show both popups
                    self._queue("ncpd_done", "The operator just completed an NCPD scanner job. "
                                             "The police pay for it.", now)
                    self._expect_shard("ncpd_done", now)

    def _district(self, place, now):
        """Only one of the large districts is worth a word, and each only once: not a room, not the next quarter. The door of the
        El Coyote Cojo is in Vista del Rey, a few steps on begins The Glen (m4mF, 2026-12-31)."""
        if not place:
            return
        area = "Dogtown" if "Dogtown" in place else place[0]  # Dogtown is a world of its own, even if it lies in Pacifica
        before, self.district = self.district, area
        if before is None or area == before:
            return
        self.waiting.pop("district", None)
        self._queue("district", f"The operator just entered this part of Night City: {', '.join(place)}. You have never said anything "
                                "about it before. The operator may know it well.", now)

    def _driving(self, payload, known, now):
        """Only a vehicle of V's own, each once, and only if V drives it. known: False if this is where V already was when the save
        was loaded."""
        record, before = payload.get("record_id"), self.driving
        if payload and payload.get("role") not in (None, "driver"):
            record = None
        self.driving = record = record if isinstance(record, str) and record else None
        if record and record != before and known:
            self._queue("vehicle", "The operator is at the wheel of one of their own vehicles, named in the CONTEXT. You have never said "
                                   "anything about it before. The operator may know it well.", now)

    def _in_story_job(self):
        title = clean(self.facts.get("ACTIVE_QUEST").get("quest_title"))
        return bool(self.s["quiet_story_jobs"] and title and not OWN_GOALS.search(self.objective or "")
                    and (title in self.story_titles or self.story_job(title)))

    def advice_unsaid(self):
        """The conversation was quicker: he may give his advice before the next one."""
        with self.lock:
            self.minded.discard(self.quest)

    def _mind_words(self, now, moved):
        """The objective has just become a conversation (moved), or V turned to a job with one: the first time in a job,
        he may advise to mind the answers. Said before the conversation or not at all, then at the next one.
        What V already followed when the save was loaded is no news."""
        title, before = clean(self.facts.get("ACTIVE_QUEST").get("quest_title")), self.quest
        if not title:
            return
        self.quest = title
        turned = before not in (None, title)
        if moved or turned:
            self.waiting.pop("mind_words", None)
            if title not in self.minded and CONVERSATION.match(self.objective or "") and self.sensitive(title):
                self._queue("mind_words", "The operator is about to have a conversation in which a careless answer could be "
                            "regrettable. Advise them to mind their answers, dry and polite, for example: \"Do mind your "
                            "answers, Sir. It could be rather unfortunate to upset your interlocutor.\" Use your own words. "
                            "Never say whom, what about, why, or what might happen, and do not name the job.", now)

    def _job(self, payload, now):
        title = clean(payload.get("title"))
        name = JOB_NAMES.get(payload.get("job_type"), "side job")
        job = f'the {name} "{title}"' if title else f"a {name}"
        state = payload.get("state")
        self.scenes.job(title, state)
        if FLASHBACK_JOBS.search(title):
            return  # may arrive just before or after the flashback
        if title and payload.get("job_type") in STORY_TYPES:
            self.story_titles.add(title)
        if state in ("Succeeded", "Failed"):
            done = state == "Succeeded"
            if self.s["quiet_story_jobs"] and (
                    payload.get("job_type") in STORY_TYPES or title in self.story_titles or self.story_job(title)):
                self.waiting.pop("iconic", None)
                return  # the end of a story speaks for itself
            self.waiting.pop("ncpd_done", None)
            self.waiting.pop("iconic", None)  # V is about to leave the place
            self._queue("job_done" if done else "job_failed",
                        f"The operator just {'completed' if done else 'failed'} {job}. "
                        "You do not know how it went.", now)
            if done and payload.get("job_type") == "Contract":
                self._expect_shard("job_done", now)

    def own_quest_open(self, title, longest):
        """Is this quest about him open, and has been for no longer than that? Unknown after loading, then no."""
        with self.lock:
            return bool(self.own_open and self.own_open[0] == title and self.clock() - self.own_open[1] < longest)

    def _own_job(self, title, state, now):
        self.own_open = (title, now) if state == "Active" else None
        if state == "Active":
            self.own_job = title
            self._queue("own_job", "", now)
        elif title == self.own_job:
            self.waiting.pop("own_job", None)  # over before he came to mention it

    def _own_job_event(self):
        tracked = clean(self.facts.get("ACTIVE_QUEST").get("quest_title")) == self.own_job
        return (f'A new entry in the operator\'s journal is about you: "{self.own_job}". It leads to the next part of your '
                "own damaged memory. Say so in one short sentence and mention the entry by name. "
                + ("The operator is already following it, what it takes is the objective in the CONTEXT." if tracked else
                   "You do not know yet what it takes."))

    def drop(self, kind):
        """No longer worth a word."""
        with self.lock:
            self.waiting.pop(kind, None)

    def _keep(self, kinds, now):
        """What must not get lost does not grow old while he has something more important to say."""
        for kind in kinds & self.waiting.keys():
            event, ready, _ = self.waiting[kind]
            self.waiting[kind] = (event, ready, now + KINDS[kind][2])

    # A scanner job usually ends with a shard as evidence. The game reports the finished job when V
    # takes it, about two seconds before the text opens. The remark on the text goes first.
    def _remark_on_evidence(self, now):
        if self.shard_title:
            self._queue("shard", f'The operator just read the data shard "{self.shard_title}", see CONTEXT. It is the evidence from the '
                        "NCPD scanner job they just finished. Remark on what the shard says, not on the job or the payment.", now)
        self.evidence = "shard" in self.waiting

    def _expect_shard(self, kind, now):
        wait = self.s["ncpd_shard_wait_s"]
        if kind not in self.waiting or self._gap("shard") is None and not self.s["shard_auto_read"]:
            return
        if now - self.shard_at <= SHARD_BEFORE_S:
            self._remark_on_evidence(now)
            if self.evidence:
                self._after_shard(now)
        elif not isinstance(wait, bool) and isinstance(wait, (int, float)):
            self.shard_wait = now + wait

    def _shard_of_job(self, now):
        """A shard was opened: True if a finished scanner job was waiting for it."""
        expected = self.shard_wait is not None
        self.shard_wait = None
        if expected:
            self._after_shard(now)
        return expected

    def _after_shard(self, now):
        for kind in SCANNER_DONE:
            if kind in self.waiting:
                event, ready, _ = self.waiting[kind]
                self.waiting[kind] = (event + " The evidence shard was already dealt with, do not mention it again.",
                                      ready, now + AFTER_SHARD_S)

    def _hold_for_shard(self, now):
        """True while the end of a scanner job waits for the remark on its shard."""
        if "shard" not in self.waiting:
            self.evidence = False
        elif self.evidence:
            return True
        if self.shard_wait is not None and now >= self.shard_wait:
            self.shard_wait = None
        return self.shard_wait is not None and any(kind in self.waiting for kind in SCANNER_DONE)

    def _combat(self, in_combat, now):
        if in_combat is True:
            if self.fight_start is None:
                self.fight_start = now
                self.lowest = self._percent() or 100.0
                self.lost = 0.0
                self.pending = None
                self.ride_s, self.fight_race = 0.0, self._racing(now)
            self.fight_quiet = None
        elif in_combat is False and self.fight_start is not None and self.fight_quiet is None:
            self.fight_quiet = now

    def _racing(self, now):
        return bool(self.vehicle and self.race_since is not None and now - self.race_since < RACE_MAX_S)

    def _note_in_race(self, now):
        """A race gets its report even if the game never called it a fight."""
        if self._racing(now) and not self.race:
            self.race = {"setting": "race", "fights": 0, "seconds": 0, "lowest": 100, "lost": 0,
                         "down": 0, "unconscious": 0, "wrecked": 0}

    def _add_to_race(self, fight):
        race = self.race or {"setting": "race", "fights": 0, "seconds": 0, "lowest": 100, "lost": 0,
                             "down": 0, "unconscious": 0, "wrecked": 0}
        for key in ("seconds", "lost", "down", "unconscious", "wrecked"):
            race[key] += fight[key]
        race["lowest"] = min(race["lowest"], fight["lowest"])
        race["fights"] += 1
        self.race = race

    def _race_result(self):
        late, percent = self._count_defeats(), self._percent()  # defeats since the last of the fights
        return dict(self.race, now=None if percent is None else round(percent),
                    **{key: self.race[key] + late[key] for key in late})

    def _ride(self, now):
        """Runs on every tick: how much of the fight happened in a vehicle."""
        if self.fight_start is not None and self.fight_quiet is None and self.vehicle:
            self.ride_s += now - (self.last_tick if self.last_tick is not None else now)
            self.fight_race = self.fight_race or self._racing(now)
        self.last_tick = now

    def _health(self, payload, now):
        percent = self._percent()
        if payload.get("life_state") == "dead":
            self._reset()  # no jokes over a dead operator
            self.health_armed = False
            return
        if percent is None:
            return
        if self.fight_start is not None:
            self.lowest = min(self.lowest, percent)
            if self.last_percent is not None:
                self.lost += max(0.0, self.last_percent - percent)
        self.last_percent = percent
        if percent >= self.s["low_health_rearm_percent"]:
            self.health_armed = True
        self._check_health(now)

    def _check_health(self, now):
        """Also runs on every tick, so a warning that could not be spoken is retried."""
        percent = self._percent()
        if (not self.s["enabled"] or not self.s["low_health"] or not self.allows("low_health") or not self.health_armed
                or percent is None or percent >= self.s["low_health_percent"]
                or self.fight_start is None or self.fight_quiet is not None or self._in_menu()
                or now - self.last_warning < self.s["low_health_cooldown_s"]):
            return
        if self.warn():
            self.health_armed = False
            self.last_warning = now

    def tick(self):
        with self.lock:
            now = self.clock()
            if self.flashback():
                self._reset()
                return
            self._ride(now)
            self._check_health(now)
            fight = self._fight_over(now)
            self.scenes.tick(paused=self._in_menu())
            if not self.s["enabled"] or self.silent():  # nothing is kept for later either
                self.waiting.clear()
                self.pending = self.race = None
                self.defeats, self.wrecks = [], []  # no report will come, so nothing waits for one
                return
            if fight and fight["setting"] != "race":
                self.fought(fight)
            if fight and fight["setting"] == "race":
                self._add_to_race(fight)
            elif fight and self._many(fight) and self._report_due("combat_end", now) and not self._in_story_job():
                self.pending = (fight, now)
            if self.race and self.fight_start is None and not self.pending and not self._racing(now):
                self.pending, self.race = (self._race_result(), now), None
            if self.settling():
                self._keep(TO_DO, now)
            if self.absorbed():  # not made up for afterwards
                for kind in PASSING:
                    self.waiting.pop(kind, None)
            if self.waking():  # his first words come first, the rest lines up behind them
                self._keep({*ALWAYS, *TO_DO}, now)
                if self.pending:
                    self.pending = (self.pending[0], now)
                return
            talking = self.johnny() or self.fight_start is None and self.talking()  # what others shout in a fight does not count
            if talking or self.story():
                if self.waiting.pop("mind_words", None):  # too late for this conversation
                    self.advice_unsaid()
            if talking:  # may take minutes, but then he acknowledges what happened
                self._keep({*ALWAYS, *TO_DO}, now)
                if self.pending:
                    self.pending = (self.pending[0], now)
            quiet = self._in_menu() or self.story() or talking
            if self.pending:
                fight, since = self.pending
                if now - since > self.s["report_wait_s"]:
                    logging.info("Fight report skipped (menu, scene or conversation took too long)")
                    self.pending = None
                elif not quiet and self.report(fight):
                    self.pending = None
                    self.last_kind["combat_end"] = self.last_remark = now
                return
            if self._stealth_over(now, quiet):
                self.last_kind["stealth_end"] = self.last_remark = now
                return
            self._next_remark(now, quiet)

    def _next_remark(self, now, quiet):
        for kind, (_, _, expires) in list(self.waiting.items()):
            if now > expires:
                del self.waiting[kind]
        recalling = self.recalling()
        if recalling:
            self._keep({"own_job"}, now)
        if quiet:
            return
        fighting = self.fight_start is not None
        hold = self._hold_for_shard(now)
        order = sorted(self.waiting, key=lambda k: -KINDS[k][3])
        for kind in order:
            event, ready, _ = self.waiting[kind]
            evidence = hold and self.evidence and kind == "shard"
            if hold and not evidence and kind != "job_failed":
                continue
            if kind in TO_DO and self.settling():
                continue
            if kind == "own_job":
                if recalling:
                    continue
                event = self._own_job_event()
            gap = self._gap(kind)
            if gap is None:
                del self.waiting[kind]
                continue
            if now < ready or fighting:
                continue
            if (now - self.last_kind.get(kind, float("-inf")) < gap and not evidence
                    or kind in ONCE and not self.is_new(kind, self._subject(kind))):
                del self.waiting[kind]
                continue
            if kind not in (*ALWAYS, "mind_words") and not evidence and now - self.last_remark < self.s["min_gap_s"]:
                continue  # may still fit before it expires
            if kind in ONCE:
                self.telling[kind] = self._subject(kind)
            if self.remark("evidence" if evidence else kind, event):
                self.last_kind[kind] = self.last_remark = now
                del self.waiting[kind]
                if kind == "mind_words":
                    self.minded.add(self.quest)
                if kind == "iconic":
                    self.finds_mentioned.add(self.find)
            return

    def _count_defeats(self):
        self.inside |= {person for _, people in self.wrecks for person in people or ()}
        # Driver and vehicle count once. If the people inside are unknown, the moment decides.
        blind = [when for when, people in self.wrecks if people is None]
        down = [how for when, how, person in self.defeats if person not in self.inside
                and not any(-1 <= when - then <= 3 for then in blind)]
        counts = {"down": len(down), "unconscious": down.count("Unconscious"), "wrecked": len(self.wrecks)}
        self.defeats, self.wrecks = [], []
        return counts

    def _stealth_over(self, now, quiet):
        """Takedowns without a fight. If a fight follows instead, they go into its report."""
        if self.fight_start is None and not self.race:  # blown up without any fight: not worth a report
            self.wrecks = [wreck for wreck in self.wrecks if now - wreck[0] <= WRECK_KEEP_S]
        if not self.defeats or self.fight_start is not None or self._racing(now) or self.race:
            return False
        idle = now - self.defeats[-1][0]
        if not self._on("stealth_end") or not self._report_due("stealth_end", now) or idle > self.s["stealth_settle_s"] + 120:
            self.defeats = []
            return False
        if idle < self.s["stealth_settle_s"] or quiet:
            return False
        defeats, wrecks = self.defeats, self.wrecks
        counts = self._count_defeats()
        if not self._many(counts) or self._in_story_job():  # with none at all: only the people in a vehicle that was blown up
            return False
        if self.report(dict(counts, stealth=True)):
            return True
        self.defeats, self.wrecks = defeats, wrecks
        return False

    def _fight_over(self, now):
        if self.fight_quiet is None or now - self.fight_quiet < self.s["combat_settle_s"]:
            return None
        lasted = self.fight_quiet - self.fight_start
        lowest, percent = self.lowest, self._percent()
        driving = self.ride_s >= lasted / 2
        setting = "race" if driving and self.fight_race else "vehicle" if driving else "foot"
        self.fight_start = self.fight_quiet = None
        if not self._on("combat_end"):
            self._count_defeats()  # switched off, so nobody takes them for silent ones afterwards
            return None
        if lasted < self.s["combat_min_s"]:
            return None
        return {"setting": setting, "seconds": round(lasted), "lowest": round(lowest), "lost": round(self.lost),
                "now": None if percent is None else round(percent), **self._count_defeats()}
