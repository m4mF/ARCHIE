"""Volume, comments and progress from the game's Mod Settings menu (ArchieSettings.reds of the mod).

The menu always reports all of its values. Only what differs from the last report was changed there,
so what stands in config.json, reactions.json and progression.json stays until somebody really changes it in the menu.
"""

import json
import logging

# One row of the menu sets one or more kinds of comments. ArchieLevel in ArchieSettings.reds, in this order:
# off, rarely, normal, always. False = off, otherwise the smallest distance in seconds, 0 = every time.
OFF, RARE, NORMAL, ALWAYS = range(4)
LEVELS = {
    "level_health": {"low_health": (False, 120, 30, 0)},
    "level_fights": {"combat_end": (False, 300, 0, 0), "stealth_end": (False, 300, 0, 0)},
    "level_jobs": {"job_done": (False, 600, 120, 0), "job_failed": (False, 600, 120, 0), "ncpd_done": (False, 600, 120, 0)},
    "level_finds": {"iconic": (False, 600, 120, 0)},
}
LEVEL_DEFAULTS = {  # what the menu shows before anybody has touched it, the same as in reactions.json
    "level_health": NORMAL, "level_fights": NORMAL, "level_jobs": ALWAYS, "level_finds": ALWAYS,
}
SWITCHES = {"enabled": True, "district": True, "vehicle": True, "mind_words": True, "johnny": True,
            "story_progress": False, "tech_progress": False, "memories": False}
# Try him out in full: what each switch writes into progression.json when it is on or off
UNLOCKS = {
    "story_progress": {True: {"activation": "manual"}, False: {"activation": "game"}},
    "tech_progress": {True: {"tier_source": "fixed", "fixed_tier": 5}, False: {"tier_source": "game"}},
    "memories": {True: {"memory_source": "all"}, False: {"memory_source": "story"}},
}
COMPLETIONIST = ("off", "together", "only")  # ArchieCompletionist in ArchieSettings.reds, in this order
CHECKLIST = ("off", "key")  # ArchieChecklist there, the same as MODES in ncc/server.py
CHOICES = {"completionist": COMPLETIONIST, "checklist": CHECKLIST}  # kept in config.json by their names
NUMBERS = {"volume": (100, 0, 150), "min_gap_s": (15, 0, 300)}  # default, lowest, highest


def value_of(name, reported):
    """The reported value in our terms, None if it makes no sense."""
    if name in SWITCHES:
        return reported if isinstance(reported, bool) else None
    if isinstance(reported, bool) or not isinstance(reported, (int, float)):
        return None
    if name in NUMBERS:
        _, lowest, highest = NUMBERS[name]
        return int(reported) if lowest <= reported <= highest else None
    if name in CHOICES and reported == int(reported) and 0 <= reported < len(CHOICES[name]):
        return CHOICES[name][int(reported)]
    if name in LEVELS and reported == int(reported) and OFF <= reported <= ALWAYS:
        return int(reported)
    return None


def default_of(name):
    if name in CHOICES:
        return CHOICES[name][0]
    return SWITCHES[name] if name in SWITCHES else NUMBERS[name][0] if name in NUMBERS else LEVEL_DEFAULTS[name]


def same(a, b):
    return a == b and isinstance(a, bool) == isinstance(b, bool)


class MenuSettings:
    """observe() gets the reports. save_config, save_reactions and save_progression(**changes) write the files."""

    def __init__(self, path, save_config, save_reactions, save_progression):
        self.path, self.save_config, self.save_reactions = path, save_config, save_reactions
        self.save_progression = save_progression
        try:
            seen = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            seen = None
        self.seen = seen if isinstance(seen, dict) else {}

    def observe(self, event):
        # Up to 0.68a the checklist had a third choice, "also when the game starts" (2). Whoever had it keeps the key. The menu
        # does not know the choice any more and may show "Off" instead: nobody has chosen that. See keep_checklist_choice().
        if self.seen.get("checklist") == "start" and event.get("checklist") in (0, 1, 2) or event.get("checklist") == 2:
            self.save_config(checklist="key")
            self.seen["checklist"] = "off" if event["checklist"] == 0 else "key"
            logging.info("Game menu | checklist = key, it no longer opens by itself when the game starts")
            self._remember()
            event = {name: value for name, value in event.items() if name != "checklist"}
        # Up to 0.80a districts and vehicles shared a row with four levels. Whoever had it off keeps it off, although the new rows show
        # "On" at first: nobody has chosen that. A change in one of them counts from then on.
        moved = [name for name in ("district", "vehicle") if isinstance(event.get(name), bool)]
        if moved and ("level_city" in self.seen or any(name in self.seen and not isinstance(self.seen[name], bool) for name in moved)):
            self.seen.pop("level_city", None)
            self.seen.update({name: event[name] for name in moved})
            self._remember()
        new = {}
        for name in (*CHOICES, *NUMBERS, *SWITCHES, *LEVELS):
            value = value_of(name, event.get(name))
            if value is not None and not (name in self.seen and same(value, self.seen[name])):
                new[name] = value
        # Up to mod v0.55a the menu had a row for this. Whoever switched it on there could not switch it off any more.
        forgotten = LEVELS.keys() & event.keys() and self.seen.pop("shard_auto_read", None)
        if forgotten:
            self.save_reactions(shard_auto_read=False)
            logging.info("Game menu | shards are read aloud only when asked for, the row for it is gone")
        if not new:
            if forgotten:
                self._remember()
            return
        # The first report shows the menu's defaults: only a real choice counts.
        changes = {name: value for name, value in new.items() if name in self.seen or not same(value, default_of(name))}
        reactions = {name: value for name, value in changes.items() if name != "volume" and name not in CHOICES and name not in UNLOCKS and name not in LEVELS}
        for name in LEVELS.keys() & changes.keys():
            reactions.update({kind: seconds[changes[name]] for kind, seconds in LEVELS[name].items()})
        progression = {}
        for name in UNLOCKS.keys() & changes.keys():
            progression.update(UNLOCKS[name][changes[name]])
        if reactions.get("low_health", False) is not False:
            reactions["low_health_cooldown_s"] = reactions["low_health"]
            reactions["low_health"] = True
        if "volume" in changes:
            self.save_config(volume=changes["volume"] / 100)
        if chosen := {name: changes[name] for name in CHOICES.keys() & changes.keys()}:
            self.save_config(**chosen)
        if reactions:
            self.save_reactions(**reactions)
        if progression:
            self.save_progression(**progression)
        if changes:
            logging.info("Game menu | changed: %s", ", ".join(f"{k} = {v}" for k, v in changes.items()))
        self.seen.update(new)
        self._remember()

    def _remember(self):
        try:
            self.path.parent.mkdir(exist_ok=True)
            self.path.write_text(json.dumps(self.seen), encoding="utf-8")
        except OSError as error:
            logging.warning("Game menu | %s not written: %s", self.path.name, error)
