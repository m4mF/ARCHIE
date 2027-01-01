"""How far A.R.C.H.I.E. is restored. Two things decide, both reported by the game mod:
- the tier of V's operating system: which functions work
- the finished main jobs: which parts of his past have come back (lore/memories, one file each)

progression.json sets the rules and is read again whenever it changes. What the game reported is
kept per playthrough in logs/progression-state.json. The language model never decides about any
of this.

He awakens after the Relic reboot, once the quest "The Sound of Silence" is through: four phone
chats, then V sleeps. The mod reports that as "awakening" (AWAKE = done). Saves that were past the
reboot before the quest was installed skip it, and without the quest the reboot alone decides.

What V has already earned when A.R.C.H.I.E. joins a playthrough is there at once, without a word.
Every main job finished from then on brings its memory back with an announcement. The game reports
no id for a playthrough, so it is told apart by life path, body, whether the Relic reboot has
happened, and time played.
"""

import json
import logging
import threading

TIERS = range(1, 6)
SCHEMA_VERSION = 3
GAP_S = 2 * 3600    # played this much without him: no longer the playthrough he was following
JUMP_S = 120        # more than this between two reports: another save may have been loaded
SAVE_EVERY_S = 60   # seconds played between two notes of the time played
AWAKENING = "q101_resurrection"  # the main job that ends with the Relic reboot
HANDWRITING = "12_handwriting"   # from it on he may wonder what damaged him, see Memories.wonders()
FINALE = "14_whole_picture"      # his whole life in one piece, several minutes long, see Archie._announce()
AWAKE = 100                      # fact archie_awakening once the quest is through, 0 = no quest
WORDS = {1: "sky", 2: "smog"}    # fact archie_word: what V told him in the chat
# function: (from this tier on, what the language model is told while it is missing)
FUNCTIONS = {
    "shard_read": (1, "reading shards aloud"),
    "vitals": (1, "vital signs"),
    "low_health": (1, None),
    "district": (2, None),
    "vehicle": (2, None),
    "shard": (2, "summarising shards"),
    "mind_words": (2, None),
    "own_job": (1, None),
    "job_done": (2, None),
    "job_failed": (2, None),
    "ncpd_done": (2, None),
    "iconic": (2, None),
    "situation": (2, "location, vehicle and current job"),
    "garage": (2, "the list of owned vehicles"),
    "combat_start": (3, None),
    "combat_end": (3, None),
    "stealth_end": (3, None),
    "combat_state": (3, "combat analysis"),
    "quickhack_ram": (3, "cyberware diagnostics"),
    "recent_memory": (4, "remembering what you did together"),
    "diary": (5, None),
}
# He names the districts once his city data is up to date. Without the quest that brings it, he waits for the memory
# in which he learns how he lives beside V: until then they are strangers, see STRANGER_NOTE.
FAMILIAR = "07_lodger"
OLD_MAP_NOTE = ("\nYOUR CITY DATA IS OUT OF DATE: you were silent for an unknown time, and your map of Night City is from before. "
                "You are sure only of Megabuilding H10, which you measured yourself. If the operator asks where they are, you may "
                "read the name of the place from the CONTEXT, that is what V's interface shows, but say that you can vouch for "
                "nothing beyond the name. Do not say what any place, street, company or gang in the city is like or known for: your "
                "knowledge of it may be long outdated. Any DataTerm, the public terminals for fast travel, would give you a current "
                "map, and there is one right outside V's apartment in Megabuilding H10. Never guess how long you were silent.")
STRANGER_NOTE = ("\nYOU AND THE OPERATOR HAVE ONLY JUST MET: be polite, attentive and a little reserved, like a guest in a "
                 "stranger's house. Dry humour is welcome, but at the expense of the situation or of yourself, not of the "
                 "operator, their taste or their habits. You are not a team yet: do not say \"we\", \"us\" or \"our\" for the two of "
                 "you, and never \"another\" or \"again\" as if you had seen such things together.")
# How far a playthrough is with the city data: he lacks it, he has said so (only up to 0.72a, now he goes on at once), he has
# pointed out the DataTerm, he has said that the data is there.
CITY_STEPS = ("outdated", "explained", "sensed", "updated")
EARLY_NOTE = ("\nTHE STORY HAS ONLY JUST BEGUN: you know of no debt to Viktor Vektor, paid or unpaid. Never bring up "
              "the Relic or Mr. Linder yourself, they mean nothing to the operator yet.")
DEFAULTS = {"tier_source": "game", "fixed_tier": 5, "memory_source": "story", "activation": "game", "several_os": "highest",
            "save_name": "", "announcements": True, "announce_gap_s": 90, "os_overrides": {}, "functions": {}}
QUALITIES = ("Common", "Uncommon", "Rare", "Epic", "Legendary")


def item_tier(item, overrides):
    """1 to 5, or None. Plus variants stay in their main tier. An override of 0 ignores the item."""
    wanted = overrides.get(item.get("id")) if isinstance(overrides, dict) else None
    if type(wanted) is int and 0 <= wanted <= 5:
        return wanted or None
    quality = item.get("quality")
    if isinstance(quality, (int, float)) and not isinstance(quality, bool) and -0.5 < quality < 4.5:
        return int(quality + 0.5) + 1
    name = str(item.get("quality_name") or "").replace("Plus", "")
    return QUALITIES.index(name) + 1 if name in QUALITIES else None


class Progression:
    """story: name of each memory -> the main jobs it needs, in the order they are announced"""

    def __init__(self, settings, state_path, story):
        self.settings, self.path, self.story = settings, state_path, story
        self.lock = threading.RLock()
        self.s = dict(DEFAULTS)
        self.saves, self.last_save = self._load()
        self.current = None     # name of the playthrough in saves, once the game has reported it
        self.waiting = self._new_state("midway")  # stands in until then
        self.on_switch = lambda: None  # called when another playthrough was loaded
        self.scope = None       # life path and body
        self.settling = False   # awake, but the quest "The Sound of Silence" is not over yet
        self.city_data = None   # True once V has used a DataTerm for him, False before, None without the quest
        self.recording_seen = False  # V has let him look at the test recording, see server_scene.py
        self.book = 0                # "Spellbound": 1 = V has the old book, 2 = V has cracked it, see book_scene.py
        self.told_early = set()      # memories told before the mod reports their job, see johnny.py
        self.hears_johnny = False    # "Voices Carry" is done, see johnny.py
        self.in_h10 = True      # V is in the megabuilding he measured
        self.upstairs = True    # on the floors where the apartment and its DataTerm are
        self.asleep = False     # a first report says: before the reboot
        self.played = None      # seconds played in it
        self.reading = None     # last (scope, tier, rebooted, jobs, awake) from the game
        self.confirmed = False  # the same reading came twice since the last loading screen
        self.continued = False  # no loading screen since the last confirmed report
        self.told = None
        self.jobs_missing = False
        self.refresh()

    # --- settings and state ---------------------------------------------
    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            version = data["schema_version"]
            if version not in (1, 2, SCHEMA_VERSION):
                raise ValueError(f"unknown version {version}")
            saves = {}
            for name, state in data["saves"].items():
                if version == 1 and not state["unlocked_at"]:
                    continue  # empty ones came from the character in the main menu
                joined = "before" if state.get("joined") == "before" else "midway"
                rebooted = state.get("rebooted") is True
                saves[name] = {
                    "activated": state["activated"] is True,
                    "active_tier": int(state["active_tier"]),
                    "finished_jobs": [], "announced_memory_ids": [],
                    # Up to version 2 the memories followed the operating system: they start afresh.
                    "caught_up": joined == "before" and not rebooted,
                    "joined": joined, "rebooted": rebooted,
                    "word": state.get("word") if state.get("word") in WORDS.values() else None,
                    "replies": [str(reply) for reply in state.get("replies") or []],
                    "city": state.get("city") if state.get("city") in CITY_STEPS else None, "finale": None,
                    "wonder": state.get("wonder") is True,
                    "cause": state.get("cause") if isinstance(state.get("cause"), str) else None,
                    "first_seen": int(state.get("first_seen", 0)), "last_seen": int(state.get("last_seen", 0))}
                if version == SCHEMA_VERSION:
                    saves[name].update(
                        finished_jobs=[str(job) for job in state["finished_jobs"]],
                        announced_memory_ids=[str(memory) for memory in state["announced_memory_ids"]],
                        caught_up=state["caught_up"] is True, finale=state.get("finale") or None)
                    if "finale" not in state and FINALE in state["announced_memory_ids"]:
                        # Until 2026-12-27 it was one sentence, and a question could swallow it: now he tells it once.
                        saves[name]["announced_memory_ids"].remove(FINALE)
            if version != SCHEMA_VERSION:
                self.path.with_suffix(f".v{version}.bak").write_text(json.dumps(data, indent=1), encoding="utf-8")
                logging.info("Progress | memories now depend on the main jobs, their old state "
                             "has been reset.")
            last = data.get("last_save", data.get("last_scope"))
            return saves, last if last in saves else None
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            logging.warning("Progress | %s cannot be read (%s), starting afresh. The old file is kept as .bak.",
                            self.path.name, error)
            try:
                self.path.replace(self.path.with_suffix(".bak"))
            except OSError:
                pass
        return {}, None

    def _save(self):
        if not self.saves:
            return
        try:
            self.path.parent.mkdir(exist_ok=True)
            part = self.path.with_suffix(".tmp")
            part.write_text(json.dumps({"schema_version": SCHEMA_VERSION, "last_save": self.last_save,
                                        "saves": self.saves}, ensure_ascii=False, indent=1), encoding="utf-8")
            part.replace(self.path)
        except OSError as error:
            logging.warning("Progress | not saved: %s", error)

    @staticmethod
    def _new_state(joined, played=0):
        return {"activated": False, "active_tier": 0, "finished_jobs": [], "announced_memory_ids": [],
                "joined": joined, "caught_up": joined == "before",
                "rebooted": False, "word": None, "replies": [], "city": None, "finale": None,
                "wonder": False, "cause": None, "first_seen": played, "last_seen": played}

    def refresh(self):
        """Take over progression.json if it changed."""
        with self.lock:
            changed = self.settings.changed()
            if changed is None:
                return
            s = dict(DEFAULTS, **changed)
            for key, allowed in (("tier_source", ("fixed", "game")), ("activation", ("manual", "game")),
                                 ("memory_source", ("story", "all")),
                                 ("several_os", ("highest", "lowest", "first")), ("fixed_tier", tuple(TIERS))):
                if s[key] not in allowed or isinstance(s[key], bool):
                    logging.warning("Progress | %s in progression.json must be one of: %s. Using %r.",
                                    key, ", ".join(map(str, allowed)), self.s[key])
                    s[key] = self.s[key]
            self.s = s
            self._tell()

    def _state(self):
        return self.saves.get(self.current or self.last_save, self.waiting)

    def _choose(self, rebooted, played, awake):
        """Name of the playthrough this report belongs to; a new one starts from zero."""
        base = str(self.s["save_name"] or self.scope or "default")
        mine = {name: state for name, state in self.saves.items() if name.split(" #")[0] == base}
        if rebooted is None:
            return self.current if self.current in mine else self.last_save if self.last_save in mine else base
        at = played or 0
        followed = {name: abs(state["last_seen"] - at) for name, state in mine.items()
                    if state["joined"] == "before" and state["rebooted"] <= rebooted
                    and state["first_seen"] <= at <= state["last_seen"] + GAP_S}
        if followed:
            return min(followed, key=followed.get)
        if rebooted and awake is not False:
            return base
        number = 2
        while f"{base} #{number}" in self.saves:
            number += 1
        return f"{base} #{number}"

    def _switch(self, rebooted, played, continued, awake):
        """continued: no loading screen and no jump in time since the last report."""
        state = self.saves.get(self.current)
        base = str(self.s["save_name"] or self.scope or "default")
        if not (continued and state and self.current.split(" #")[0] == base
                and not (rebooted is False and state["rebooted"])):
            name, before = self._choose(rebooted, played, awake), self.current or self.last_save
            if name not in self.saves:
                self.saves[name] = self._new_state("before" if awake is False else "midway", played or 0)
            self.current = self.last_save = name
            if name != before:
                logging.info("Progress | playthrough: %s", name)
                if before:
                    self.on_switch()
            self._save()
            state = self.saves[name]
        state["rebooted"] = state["rebooted"] or rebooted is True
        if played is not None:
            state["first_seen"] = min(state["first_seen"], played)
            if played - state["last_seen"] >= SAVE_EVERY_S or played < state["last_seen"]:
                state["last_seen"] = played
                self._save()

    def _tell(self):
        now = (self.active, self.tier, tuple(self._recovered()), self.s["tier_source"], self.s["memory_source"])
        if now == self.told:
            return
        self.told = now
        if not self.active:
            logging.info("Progress | not awakened yet: A.R.C.H.I.E. stays silent until after the Relic reboot, "
                         "or until the quest \"The Sound of Silence\" is through.")
            return
        logging.info("Progress | functions tier %d (%s), memories %d of %d%s", self.tier,
                     "fixed setting" if self.s["tier_source"] == "fixed" else "from the game",
                     len(now[2]), len(self.story),
                     " (all, fixed setting)" if self.s["memory_source"] == "all" else
                     ", missing: " + ", ".join(name for name in self.story if name not in now[2])
                     if len(now[2]) < len(self.story) else "")

    # --- what the game reports ------------------------------------------
    def loading(self):
        """A save is being loaded: nothing counts until the game has reported again."""
        with self.lock:
            self.reading, self.confirmed, self.asleep = None, False, False
            self.settling, self.city_data = False, None
            self.recording_seen = self.hears_johnny = False
            self.book = 0
            self.told_early.clear()
            self.continued = False

    def observe(self, event):
        """A PROGRESS event of the game mod. Only a reading that comes twice in a row counts."""
        with self.lock:
            who = [str(event[key]) for key in ("life_path", "body") if event.get(key)]
            scope = "-".join(who) if len(who) == 2 else self.scope
            played = event.get("played_s")
            systems = event.get("systems")
            tiers = [item_tier(item, self.s["os_overrides"])
                     for item in (systems if isinstance(systems, list) else []) if isinstance(item, dict)]
            tiers = [tier for tier in tiers if tier]
            pick = {"highest": max, "lowest": min, "first": lambda found: found[0]}[self.s["several_os"]]
            fact = event.get("q101_done")
            rebooted = fact > 0 if type(fact) is int else None
            quest = event.get("awakening")
            # In the quest he is asleep even after the reboot
            awake = quest == AWAKE if rebooted and type(quest) is int and quest > 0 else rebooted
            self.settling = quest == AWAKE and event.get("awakening_over") == 0  # None: mod before v19
            city = event.get("city_data")  # None: mod before v28
            self.city_data = city > 0 if quest == AWAKE and type(city) is int else None
            self.recording_seen = event.get("recording_seen") == 1
            self.hears_johnny = event.get("voices") == 1
            self.book = event.get("book") if type(event.get("book")) is int else 0
            self.in_h10 = event.get("in_h10") is not False
            self.upstairs = event.get("upstairs") is not False
            jobs = event.get("jobs_done")
            jobs = frozenset(jobs.split()) if isinstance(jobs, str) else None
            if rebooted and jobs is not None and AWAKENING not in jobs:
                jobs = None  # contradicts the reboot: the list is not to be trusted
            reading = (scope, pick(tiers) if tiers else None, rebooted, jobs, awake)
            again, self.reading = reading == self.reading, reading
            if not again:
                self.confirmed = False
                # Falling silent needs no second report, waking up does.
                self.asleep = awake is False and self.s["activation"] == "game"
                logging.info("Progress | the game reports operating system %s, Relic reboot %s, awakening quest %s, save %s, "
                             "playtime %s, finished main jobs %s", self._describe(systems, reading[1]),
                             {True: "done", False: "not yet", None: "unknown"}[reading[2]],
                             {0: "none", AWAKE: "done"}.get(quest, "running" if type(quest) is int else "unknown"),
                             scope or "unknown", "unknown" if type(played) is not int else f"{played // 3600} h",
                             "unknown" if jobs is None else len(jobs))
                if rebooted and jobs is None and not self.jobs_missing:
                    self.jobs_missing = True
                    logging.warning("Progress | the game reports no main jobs, so new memories cannot "
                                    "come back. Is version 8 or newer of the mod installed?")
                return
            played = played if type(played) is int else None
            continued = self.continued and not (played is not None and self.played is not None
                                                and not 0 <= played - self.played <= JUMP_S)
            self.confirmed = self.continued = True
            self.asleep = False
            self.scope, self.played = scope, played
            self._switch(rebooted, played, continued, awake)
            self._apply(reading[1], awake, jobs, WORDS.get(event.get("awakening_word")), event.get("chat_replies"))
            self._tell()

    @staticmethod
    def _describe(systems, tier):
        if not isinstance(systems, list) or not systems:
            return "unknown"
        names = ", ".join(str(item.get("id") or "?") for item in systems if isinstance(item, dict))
        return f"{names} (tier {tier or 'unknown'})"

    def _apply(self, tier, awake, jobs, word, replies=None):
        state = self._state()
        before = json.dumps(state)
        if awake is not None:
            state["activated"] = awake
        if awake is False:
            state["city"] = None
        elif self.city_data is False and state["city"] in (None, "updated"):  # updated: an earlier save was loaded
            state["city"] = "sensed" if state["city"] else "outdated"
        if awake is False:  # a save from before he awakened: his first words are still to come
            state["announced_memory_ids"] = [name for name in state["announced_memory_ids"]
                                             if self.story.get(name) != (AWAKENING,)]
        state["word"] = word or state["word"]
        if isinstance(replies, str):  # None: mod before v22
            state["replies"] = sorted(replies.split())
        if self.active:
            # Unknown tier: the last confirmed one stays, at the very start it is tier 1.
            state["active_tier"] = tier or state["active_tier"] or 1
        if jobs is not None:
            state["finished_jobs"] = sorted(jobs)
            if state["activated"] and not state["caught_up"]:
                # He joins a running playthrough: what V has done so far, he knows already.
                state["caught_up"], state["announced_memory_ids"] = True, self._by_story()
        if json.dumps(state) != before:
            self._save()

    # --- what the rest of the core asks ---------------------------------
    @property
    def active(self):
        with self.lock:
            return self.s["activation"] == "manual" or (self._state()["activated"] and not self.asleep)

    @property
    def tier(self):
        """For the functions: follows the equipped operating system, up and down."""
        with self.lock:
            if not self.active:
                return 0
            return self.s["fixed_tier"] if self.s["tier_source"] == "fixed" else self._state()["active_tier"] or 1

    def _recovered(self):
        """Memories whose main jobs are finished in the save that is loaded."""
        if not self.active:
            return []
        if self.s["memory_source"] == "all":
            return list(self.story)
        found = self._by_story()
        return [name for name in self.story if name in found or name in self.told_early]

    @property
    def early(self):
        """Awake although the Relic reboot is still to come in this playthrough (activation: manual)."""
        with self.lock:
            state = self._state()
            return self.active and state["joined"] == "before" and not state["rebooted"]

    def _by_story(self):
        """Memories by finished main jobs alone, whatever memory_source says."""
        finished = set(self._state()["finished_jobs"])
        if not self.early:
            finished.add(AWAKENING)
        return [name for name, jobs in self.story.items() if finished.issuperset(jobs)]

    def pending(self):
        """Recovered, but not announced yet, in the order they come back."""
        with self.lock:
            state = self._state()
            if self.s["memory_source"] == "all" or not self.s["announcements"] or not state["caught_up"]:
                return []
            return [name for name in self._recovered() if name not in state["announced_memory_ids"]]

    @property
    def waking(self):
        """He has just awakened, and his first words are still to come. Until then he says nothing else on his own."""
        return any(self.story[name] == (AWAKENING,) for name in self.pending())

    def city_line(self, after_first_words=False):
        """Which of persona.CITY_LINES he still has to say: his map is old, or it is up to date now.
        after_first_words: what follows them, asked before he has said them."""
        with self.lock:
            step = self._state()["city"]
            if not self.active or self.waking and not after_first_words or self.city_data is None or step in (None, "updated"):
                return None
            if self.city_data:
                return "updated"
            if step == "outdated":
                return "outdated_outside" if not self.in_h10 else "outdated" if self.upstairs else "outdated_below"
            return None if step == "sensed" else "sensed" if self.upstairs else "sensed_outside"

    def city_told(self, line, playthrough=None):
        with self.lock:
            self.saves.get(playthrough, self._state())["city"] = "updated" if line == "updated" else "sensed"
            self._save()

    @property
    def strangers(self):
        with self.lock:
            return self.active and FAMILIAR in self.story and FAMILIAR not in self.memories()

    def manner_note(self):
        """For every prompt: how well he knows the city and the operator."""
        with self.lock:
            return ((OLD_MAP_NOTE if self.active and self.city_data is False else "")
                    + (STRANGER_NOTE if self.strangers else ""))

    def memories(self):
        """What he can tell. A recovered memory counts from its announcement on."""
        with self.lock:
            pending = self.pending()
            return [name for name in self._recovered() if name not in pending]

    def allows(self, function):
        first = self.s["functions"].get(function) if isinstance(self.s["functions"], dict) else None
        if type(first) is not int:
            first = FUNCTIONS[function][0]
        if not self.active or self.tier < first:
            return False
        if function != "district" or self.s["tier_source"] == "fixed":
            return True
        return self.city_data if self.city_data is not None else not self.strangers

    def missing_note(self):
        """For the prompt: what he cannot do yet."""
        missing = [words for name, (_, words) in FUNCTIONS.items() if words and not self.allows(name)]
        note = EARLY_NOTE if self.early else ""
        if not missing:
            return note
        return note + ("\nNOT YET RESTORED in you: " + "; ".join(missing) + ". If the operator asks for one of these, say "
                "briefly that this part of you is not available yet. Do not guess the answer.")

    @property
    def word(self):
        """What V gave him in the phone chat, "sky" or "smog". None if he awoke without the quest."""
        with self.lock:
            return self._state()["word"]

    def replies(self):
        """Ids of what V answered him in the phone chat, see lore/chat_replies.json."""
        with self.lock:
            return self._state()["replies"]

    def ready_to_announce(self):
        with self.lock:
            return self.confirmed

    @property
    def playthrough(self):
        """(name, whether entries without a name belong to it), for the diary"""
        with self.lock:
            name = self.current or self.last_save
            return name, not name or self.saves[name]["joined"] != "before"

    @property
    def finale_at(self):
        """The line of his long story at which he was cut off, None if he was not."""
        with self.lock:
            return self._state()["finale"]

    def finale_reached(self, line, playthrough=None):
        with self.lock:
            self.saves.get(playthrough, self._state())["finale"] = line
            self._save()

    @property
    def wonder(self):
        """Has he wondered aloud what damaged him? Once per playthrough."""
        with self.lock:
            return self._state()["wonder"]

    @property
    def cause(self):
        """What V told him about the damage, in V's own words."""
        with self.lock:
            return self._state()["cause"]

    def wondered(self, playthrough=None, cause=None):
        with self.lock:
            state = self.saves.get(playthrough, self._state())
            state["wonder"], state["cause"] = True, cause or state["cause"]
            self._save()

    def revealed(self, name, playthrough=None):
        """playthrough: the one it was said in, if another may have been loaded meanwhile"""
        with self.lock:
            announced = self.saves.get(playthrough, self._state())["announced_memory_ids"]
            if name not in announced:
                announced.append(name)
                self._save()
