"""Has V locked themselves out of a job for good? Every new save is checked, and the last one before it is kept.

The rules are in data/lock_rules.json. Three signs: the save calls a job failed, a job was closed by another one, or a
job that should follow never turned up. The game overwrites its autosaves, so the newest save is always copied into
A.R.C.H.I.E.'s own folder, and the copy from just before something was decided stays there. V's own saves are only read.

Some jobs lead straight into the one that closes another. Then the warning comes while V can still turn back.

What is wrong is worked out anew from each save. So a warning goes away by itself once V plays on from an older one.
"""

import json
import logging
from pathlib import Path
import shutil
import threading
import time

from ncc.saves import SAVE_FILES, saved_at

RULES = Path(__file__).resolve().parent / "data" / "lock_rules.json"
HOUR = 3600
STARTED, OVER = ("active", "completed", "failed"), ("completed", "failed")
PLAYTHROUGHS = 3        # that many are remembered, the oldest is dropped
FIRST_NUMBER = 900      # the copies are called ManualSave-900 and up, so that none can replace one of V's own

# What he says, their German is in lore/subtitles_de.json. As in completionist.py there is no "Sir" in these lines.
LOST, SEVERAL = "{job} is lost for good.", "Several jobs are lost for good."
WHICH_SAVE, SHOWN = "The checklist shows which save to load.", "The checklist has the details."


def load_rules(path=RULES):
    return json.loads(path.read_text(encoding="utf-8"))


def told_as(job, kind):
    """He speaks twice of a job that is about to be lost: while it can still be done, and when it is too late."""
    return f"soon:{job}" if kind == "soon" else job


class Save:
    """What is needed of one save: which one it is and how far the jobs were."""

    def __init__(self, folder, meta, rows):
        self.folder, self.name, self.time = folder, folder.name, meta["timestampString"]
        self.playthrough, self.played = str(meta.get("playthroughID") or ""), float(meta.get("playthroughTime") or 0)
        self.life_path = meta.get("lifePath")
        self.level = int(meta.get("level") or 0)
        self.jobs = {r["id"]: r["status"] for r in rows if r["kind"] != "activity"}
        self.warned_for = {r["id"] for r in rows if r["kind"] != "activity" and r["display_group"] in ("main", "side", "gigs")
                           and r["display_subgroup"] != "Story journal groups"}

    def key(self):
        return f"{self.time}|{self.played:.0f}"

    def reached(self, job, when):
        return self.jobs.get(job) in (STARTED if when == "started" else OVER)


class Guard:
    """store: the folder for the copies and what is remembered."""

    def __init__(self, store, rules=None):
        self.store, self.rules = store, rules or load_rules()
        self.watched = ",".join(sorted({f"{r['when']}:{r['by']}" for r in self.rules["locks"]}))
        self.lock = threading.Lock()  # he speaks in another thread
        self.memory = self._load()

    # --- the rules --------------------------------------------------------
    def problems(self, save, since):
        """{lost job: what is known about it}. since: {job: hours played when it was first seen done}"""
        found = {}
        for job in sorted(save.warned_for):
            if save.jobs[job] == "failed" and not job.startswith(tuple(self.rules["never_warn"])):
                found[job] = {"kind": "failed", "sure": True, "moments": [f"failed:{job}"]}
        for rule in self.rules["locks"]:
            if rule["lost"] in found and found[rule["lost"]]["kind"] == "failed":
                continue
            if save.jobs.get(rule["lost"]) not in OVER and save.reached(rule["by"], rule["when"]):
                before = found.get(rule["lost"], {"moments": []})
                found[rule["lost"]] = {"kind": "soon" if rule.get("soon") else "locked", "sure": rule["sure"], "by": rule["by"], "when": rule["when"],
                                       "de": rule.get("de", ""), "en": rule.get("en", ""),
                                       "moments": [*before["moments"], f"{rule['when']}:{rule['by']}"]}
        for rule in self.rules["follow_ups"]:
            job, after = rule["next"], rule["after"]
            before = (after, *rule.get("needs", ()))
            if (job in found or after in found or save.jobs.get(job) in STARTED or not all(save.reached(j, "done") for j in before)
                    or rule.get("life_path", save.life_path) != save.life_path):
                continue
            if save.played - max(since.get(j, save.played) for j in before) >= rule["hours"] * HOUR:
                choice = rule.get("choice", after)
                found[job] = {"kind": "missing", "sure": False, "by": choice, "de": rule["de"], "en": rule["en"],
                              "moments": [f"done:{choice}", f"started:{choice}"]}
        return found

    def moments(self, save):
        """What has happened up to this save that a warning may ask about: {"done:<job>", "started:<job>", "failed:<job>"}"""
        watched = {(r["when"], r["by"]) for r in self.rules["locks"] if save.jobs.get(r["lost"]) not in OVER}
        watched |= {(when, r.get("choice", r["after"])) for r in self.rules["follow_ups"] if save.jobs.get(r["next"]) not in STARTED
                    for when in ("started", "done")}
        return {f"{when}:{job}" for when, job in watched if save.reached(job, when)} | {
            f"failed:{job}" for job in save.warned_for if save.jobs[job] == "failed"}

    # --- each new save ----------------------------------------------------
    def check(self, save, others=lambda: ()):
        """The warnings for this save, the sure ones first. others() gives (played, load) for the other saves in V's
        folder, the latest first; load() gives a Save, or None if it cannot be read."""
        with self.lock:
            return self._check(save, others)

    def _check(self, save, others):
        known = self.memory["playthroughs"].setdefault(save.playthrough, {"since": {}, "before": {}, "looked": [], "told": []})
        known["seen"], last = save.time, known.get("last")
        now = self.moments(save)
        # What is not true (any more) in this save: V went back to an older one, or the job turned up after all.
        known["before"] = {moment: copy for moment, copy in known["before"].items() if moment in now}
        known["looked"] = [moment for moment in known["looked"] if moment in now]
        known["since"] = {job: min(played, save.played) for job, played in known["since"].items() if save.reached(job, "done")}
        for rule in self.rules["follow_ups"]:
            for job in (rule["after"], *rule.get("needs", ())):
                if save.reached(job, "done"):
                    known["since"].setdefault(job, save.played)
        new = now - known["before"].keys() - set(known["looked"])
        if new:
            # A save looked at with other rules says nothing about a moment nobody watched then: search them all.
            usable = last and last["played"] <= save.played and last.get("rules") == self.watched
            self._find_clean(save, new, known, last if usable else None, others())
            known["looked"] = sorted({*known["looked"], *new})
        found = self.problems(save, known["since"])
        if last is None:  # he does not bring up old stories, the page shows them
            known["told"] = [job for job, problem in found.items() if problem["sure"] and problem["kind"] != "soon"]
        current = {told_as(job, problem["kind"]) for job, problem in found.items()}
        known["told"] = [job for job in known["told"] if job in current]
        known["last"] = {"played": save.played, "moments": sorted(now), "copy": self._copy(save), "rules": self.watched}
        self._tidy()
        self._write()
        out = []
        for job, problem in sorted(found.items(), key=lambda item: (item[1]["kind"] != "soon", not item[1]["sure"], item[0])):
            before = [known["before"][m] for m in problem["moments"] if m in known["before"]]
            earlier = before[1] if problem["kind"] == "missing" and len(before) > 1 and before[1] != before[0] else None
            out.append({"job": job, **problem, "clean": before[0] if before else None, "earlier": earlier})
        return out

    def _find_clean(self, save, wanted, known, last, others):
        """For each of these moments the last save from before it: one that is still there, or the copy we took."""
        wanted = set(wanted)
        for played, load in others:
            if not wanted or last and played <= last["played"]:
                break
            older = load() if played < save.played else None
            if older is None or older.playthrough != save.playthrough:
                continue
            clean = wanted - {m for m in wanted if self._true(older, m)}
            if clean:
                known["before"].update(dict.fromkeys(clean, self._copy(older)))
                wanted -= clean
        if last:
            known["before"].update(dict.fromkeys(wanted - set(last["moments"]), last["copy"]))

    @staticmethod
    def _true(save, moment):
        when, job = moment.split(":", 1)
        return save.jobs.get(job) == "failed" if when == "failed" else save.reached(job, when)

    def to_tell(self, playthrough, warnings):
        """The sure ones he has not spoken about yet, as told() wants them. "soon:<job>": it can still be done."""
        with self.lock:
            told = self.memory["playthroughs"].get(playthrough, {}).get("told", [])
        return [name for name in (told_as(w["job"], w["kind"]) for w in warnings if w["sure"]) if name not in told]

    def told(self, playthrough, jobs):
        with self.lock:
            known = self.memory["playthroughs"].get(playthrough)
            if known is not None:
                known["told"] = sorted({*known["told"], *jobs})
                self._write()

    # --- the copies -------------------------------------------------------
    def _copy(self, save):
        """Copies the save, or finds the copy that is there already. {"copy", "name", "time", "level"}"""
        copies = self.memory["copies"]
        for number, about in copies.items():
            if about["key"] == save.key() and about["playthrough"] == save.playthrough and (self.store / number).is_dir():
                return {"copy": number, **{k: about[k] for k in ("name", "time", "level")}}
        number = next(name for name in (f"ManualSave-{n}" for n in range(FIRST_NUMBER, 100000)) if name not in copies and not (self.store / name).exists())
        part = self.store / f"{number}.part"
        shutil.rmtree(part, ignore_errors=True)
        part.mkdir(parents=True)
        for file in save.folder.iterdir():
            if file.name in SAVE_FILES:
                shutil.copy2(file, part / file.name)
        size = json.loads((part / "metadata.9.json").read_text(encoding="utf-8-sig"))["Data"]["metadata"]
        if size["timestampString"] != save.time or size.get("fileSize") != (part / "sav.dat").stat().st_size:
            shutil.rmtree(part, ignore_errors=True)
            raise ValueError("the save changed while it was copied")
        for left in range(9, -1, -1):  # a virus scanner may still be looking at the new files
            try:
                part.rename(self.store / number)
                break
            except PermissionError:
                if not left:
                    raise
                time.sleep(0.2)
        about = {"name": save.name, "time": save.time, "level": save.level}
        copies[number] = {"key": save.key(), "playthrough": save.playthrough, **about}
        return {"copy": number, **about}

    def _tidy(self):
        """Keeps only copies that a warning needs or could need, and the newest one."""
        playthroughs = self.memory["playthroughs"]
        while len(playthroughs) > PLAYTHROUGHS:
            del playthroughs[min(playthroughs, key=lambda p: saved_at({"timestampString": playthroughs[p]["seen"]}))]
        needed = {copy["copy"] for known in playthroughs.values() for copy in (*known["before"].values(), *([known["last"]["copy"]] if "last" in known else []))}
        for number in [n for n in self.memory["copies"] if n not in needed]:
            shutil.rmtree(self.store / number, ignore_errors=True)
            if not (self.store / number).exists():
                del self.memory["copies"][number]

    def _load(self):
        try:
            memory = json.loads((self.store / "memory.json").read_text(encoding="utf-8"))
            if isinstance(memory["playthroughs"], dict) and isinstance(memory["copies"], dict):
                return memory
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError) as error:
            logging.warning("Checklist | its memory of older saves is not readable, starting anew: %s", error)
        return {"playthroughs": {}, "copies": {}}

    def _write(self):
        self.store.mkdir(parents=True, exist_ok=True)
        part = self.store / "memory.tmp"
        part.write_text(json.dumps(self.memory, indent=1), encoding="utf-8")
        part.replace(self.store / "memory.json")
