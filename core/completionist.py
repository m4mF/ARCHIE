"""The completionist: one key (or the talk key and the word "Completionist") tells the next step.

In a conversation he says which answer to choose, otherwise what comes next on the route. The route, the answers
and the places where jobs begin are in completionist.json. Nothing here asks the language model, and nothing is
said without being asked. There is no "Sir" in these lines, on purpose. Their German is in lore/subtitles_de.json.
"""

from difflib import SequenceMatcher
import json
import logging
import re
import threading
import time

from job_advice import COSTS, FINAL, LAST_DOOR, TOO_LATE, URGENT, WAITING

MODES = ("off", "together", "only")  # in this order in the game's menu, see ArchieSettings.reds
OTHERWISE_S = 20      # asked again within this time: the next suggestion
CHOICES_WAIT_S = 0.8  # the mod reports the open answers up to half a second after they appear
CHOICES_AGE_S = 12    # it repeats them every 5 s
ALIKE = 0.85          # the guides do not always quote an answer to the letter

DO = "I recommend doing {job} first."
DO_BEFORE = "{other} would close it for good."
AT_THE_DOOR = "Beyond Judy's door, it will be too late."  # see Archie._last_chance()
DO_NOW = "It will not wait for long."
OTHERWISE = "Otherwise, I recommend {job}."
START = "I recommend starting {job} first."
ANYWAY = "You can also do {job}, but it may close {other} for good."
STORY = "I recommend following the main story first."
STORY_GAPS = "Watson gigs and NCPD scanners are fine in between."
FREE = {  # (gigs left there, open side quests)
    (True, True): "Do NCPD scanners, {place} gigs or side quests of your liking.",
    (True, False): "Do NCPD scanners or {place} gigs of your liking.",
    (False, True): "Do NCPD scanners or side quests of your liking.",
    (False, False): "Do NCPD scanners of your liking, or wait for a call.",
}
LEAVE = "Just remember to leave {job} for later."
LEAVE_TWO = "Just remember to leave {job} and {other} for later."
THEN = "After that, I recommend {job}."
FINALE = "Everything else on my list is done. Only {job} is left."
NO_JOBS = "I cannot see your quests yet. Try again in a moment."
CHOOSE = "Choose {number} here."
AVOID = "Don't choose {number} here."
AVOID_TWO = "Don't choose {number} or {other} here."
LIKING = "Choose to your liking."
UNKNOWN = "I don't know this one."
NO_CHOICE = "Nothing to choose right now."
ANSWERS = [*(line.format(number=n) for line in (CHOOSE, AVOID) for n in range(1, 6)), LIKING, UNKNOWN, NO_CHOICE]

PLACES = {"sts_wat": "Watson", "sts_wbr": "Westbrook", "sts_hey": "Heywood", "sts_std": "Santo Domingo", "sts_bls": "Badlands",
          "sts_cct": "City Center", "sts_pac": "Pacifica", "sts_ep1": "Dogtown"}
SMALL_TALK = {"archie", "archi", "hey", "please", "bitte", "sir", "the", "mode", "modus"}


def is_codeword(text, alone=False):
    """Little more than the word itself, also as the speech recognition mishears it or as it sounds in German (tried with
    Parakeet: Komplettionist, Kompetitionist, Complitionist). alone: nothing else is listened for, so less will do."""
    words = [word for word in re.findall(r"\w+", text.casefold()) if word not in SMALL_TALK]
    return 1 <= len(words) <= 4 and max(SequenceMatcher(None, said, word).ratio() for said in (*words, "".join(words))
                                        for word in ("completionist", "kompletionist")) >= (0.75 if alone else 0.84)


def plain(text):
    """An answer without its tag, such as [Sit], and without punctuation."""
    text = str(text).replace("\u2019", "'").replace("\u2018", "'").casefold()
    rest = re.sub(r"^\s*(?:\[[^\]]*\]\s*)+", "", text)
    return " ".join(re.findall(r"[\w']+", rest if re.search(r"\w", rest) else text))


def alike(shown, known):
    """known may also be a tag alone, such as [Shoot Royce]: then the words behind it do not matter."""
    if re.fullmatch(r"\[[^\]]*\]", known):
        return any(SequenceMatcher(None, plain(tag), plain(known), autojunk=False).ratio() >= ALIKE
                   for tag in re.findall(r"\[[^\]]*\]", str(shown)))
    shown, known = plain(shown), plain(known)
    if min(len(shown), len(known)) < 10:
        return bool(shown) and shown == known
    return SequenceMatcher(None, shown, known, autojunk=False).ratio() >= ALIKE


class Completionist:
    """mode is one of MODES. advice: the JobAdvice that reads V's open jobs."""

    def __init__(self, advice, path, clock=time.monotonic):
        data = json.loads(path.read_text(encoding="utf-8"))
        self.route, self.starts, self.notes = data["route"], data["starts"], data["notes"]
        self.conversations, self.harmless = data["conversations"], set(data["harmless"])
        self.german = data["german"]  # the wording of the known answers in a German game
        # The jobs before "Playing for Time". A.R.C.H.I.E. is still asleep then, the route is not.
        self.prologue = [entry["job"] for entry in self.route if entry.get("job", "").startswith("q00")]
        self.costs = {job: {*COSTS.get(job, ()), *data["costs"].get(job, ())} for job in {*COSTS, *data["costs"]}}
        self.advice, self.known, self.clock = advice, advice.known, clock
        self.mode = "off"
        self.choices, self.choices_at = [], float("-inf")
        self.changed = threading.Condition()
        self.asked_at, self.asked = float("-inf"), 0
        self.step = None

    # --- the answers on the screen ----------------------------------------
    def observe(self, event):
        """CHOICES from the mod: the open answers from top to bottom, an empty list once they are gone."""
        listed = event.get("choices")
        with self.changed:
            self.choices = [choice for choice in (listed if isinstance(listed, list) else [])
                            if isinstance(choice, dict) and isinstance(choice.get("text"), str)]
            self.choices_at = self.clock()
            self.changed.notify_all()

    def open_choices(self, wait=False):
        def current():
            return self.choices if self.clock() - self.choices_at <= CHOICES_AGE_S else []
        with self.changed:
            if wait and not current():
                self.changed.wait_for(current, CHOICES_WAIT_S)
            return list(current())

    def answer(self, choices, open_ids):
        """The line for these answers, or None if they are not on the list."""
        for talk in self.conversations:
            if talk["job"] and talk["job"] not in open_ids:
                continue
            for moment in talk["moments"]:
                def numbers(kind, selectable=False):
                    return [n for known in moment.get(kind, ()) for n, choice in enumerate(choices, 1)
                            if any(alike(choice["text"], text) for text in (known, *self.german.get(known, ())))
                            and not (selectable and choice.get("locked"))]
                bad = sorted(set(numbers("avoid", selectable=True)))
                good = [n for n in numbers("choose", selectable=True) if n not in bad]
                if good:
                    return CHOOSE.format(number=good[0])
                left = [n for n, choice in enumerate(choices, 1) if not choice.get("locked") and n not in bad]
                if len(bad) > 2 and left:  # there is no line for three
                    return CHOOSE.format(number=left[0])
                if bad and len(bad) < sum(not choice.get("locked") for choice in choices):
                    return AVOID.format(number=bad[0]) if len(bad) == 1 else AVOID_TWO.format(number=bad[0], other=bad[1])
                if len(set(numbers("free"))) == len(choices):
                    return LIKING
        return None

    def no_harm(self, open_ids):
        """Only jobs are open in which no answer matters later: then every answer will do, known or not."""
        return bool(open_ids & self.harmless) and all(
            job in self.harmless or self.known.get(job, {}).get("kind") in ("gig", "psycho") for job in open_ids)

    # --- the route --------------------------------------------------------
    def _title(self, job):
        return self.known[job]["title"]

    def _gigs(self, place, over):
        """(done, all) in that part of the city"""
        gigs = [job for job in self.known if PLACES.get(job[:7]) == place]
        return sum(job in over for job in gigs), len(gigs)

    def _has_gigs(self, place, jobs, over):
        done, total = self._gigs(place, over)
        reached = place != "Dogtown" or "q302_reed" in over or any(job.startswith("sts_ep1") for job in {*jobs, *over})
        return done < total and reached

    @staticmethod
    def _still(jobs, over):
        """Without what V can no longer do."""
        gone = {TOO_LATE[job] for job in jobs if job in TOO_LATE} | ({LAST_DOOR[1]} if LAST_DOOR[0] in over else set())
        return {job: objective for job, objective in jobs.items() if job not in gone}, over | gone

    def steps(self, jobs, over, here=None):
        """What to do, best first: ("do", job), ("start", job), ("anyway", job), ("free", place or None), ("finale", job).
        jobs: {id: objective} of the open jobs. here: the part of the city V is in."""
        missing = {job: sorted(self.costs[job] - over) for job in jobs if self.costs.get(job, set()) - over}
        idle = {job for job, objective in jobs.items() if WAITING.match(str(objective or ""))}
        order = [entry for entry in self.route if entry.get("job") not in URGENT]
        listed = {entry.get("job") for entry in self.route}
        order += [{"job": job} for job in self.known if job in jobs and job not in listed
                  and self.known[job]["kind"] in ("main", "side", "minor")]
        found = [("do", job) for job in jobs if job in URGENT and job not in idle]
        for entry in order:
            job = entry.get("job")
            if job is None:
                done, total = self._gigs(entry["free"], over)
                if done < min(entry["gigs"], total) and self._has_gigs(entry["free"], jobs, over):
                    found.append(("free", entry["free"]))
            elif job in jobs and job not in FINAL and job not in idle:
                for other in missing.get(job, ()):
                    if other in idle:
                        continue  # V cannot go on with it now
                    found.append(("do" if other in jobs else "start", other))
                found.append(("anyway" if job in missing else "do", job))
        places = [here, *PLACES.values()]
        rest = next((place for place in places if place and self._has_gigs(place, jobs, over)), None)
        side = any(kind == "do" for kind, _ in found)
        if rest or side:
            found.append(("free", rest))
        found += [("do", job) for job in jobs if job in idle and job not in FINAL and job not in missing]
        if not found:
            found = [("finale", job) for job in jobs if job in FINAL] or [("free", None)]
        # What closes another job is not suggested before everything that is safe
        found.sort(key=lambda step: step[0] == "anyway")
        return list(dict.fromkeys(found))

    def _prologue(self, jobs, over, here, again):
        """Until V wakes up after the heist: the story in its order, and Watson as soon as it is open to V."""
        found = sorted((job for job in self.prologue if job in jobs), key=lambda job: bool(WAITING.match(str(jobs[job] or ""))))
        roaming = "q001_01_victor" in over and "q005_heist" not in over and (here or "Watson") == "Watson"
        steps = [("do", job) for job in found] + [("free", "Watson")] * (roaming and bool(found))
        if not steps:
            self.step = "story"
            return [STORY] + [STORY_GAPS] * roaming
        place = again % len(steps)
        kind, what = self.step = steps[place]
        if kind == "free":
            side = any(self.known[job]["kind"] in ("side", "minor") for job in jobs)
            return [FREE[self._has_gigs(what, jobs, over), side].format(place=what)]
        return ([(OTHERWISE if place else DO).format(job=self._title(what))]
                + ([self.notes[what]] if what in self.notes else [])
                + [STORY_GAPS] * (roaming and not place and what != "q005_heist"))

    def plan(self, current, here=None, again=0):
        """The sentences for the next step. again: how often V has asked for another one."""
        if current is None:
            self.step = None
            return [NO_JOBS]
        jobs, over = {job["id"]: job.get("objective") for job in current[0]}, current[1]
        if "q101_resurrection" not in over:
            return self._prologue(jobs, over, here, again)
        jobs, over = self._still(jobs, over)
        steps = self.steps(jobs, over, here)
        place = again % len(steps)
        kind, what = self.step = steps[place]
        closing = [job for job in jobs if job in FINAL or self.costs.get(job, set()) - over]
        if kind == "free":
            side = any(self.known[job]["kind"] in ("side", "minor") and job not in closing for job in jobs)
            lines = [FREE[bool(what), side].format(place=what)]
            titles = [self._title(job) for job in closing]
            if len(titles) == 1:
                lines.append(LEAVE.format(job=titles[0]))
            elif titles:
                lines.append(LEAVE_TWO.format(job=titles[0], other=titles[1]))
            after = next((job for next_kind, job in steps[place + 1:] if next_kind == "do"), None)
            return lines + ([THEN.format(job=self._title(after))] if after else [])
        title = self._title(what)
        if kind == "finale":
            return [FINALE.format(job=title)]
        if kind == "anyway":
            return [ANYWAY.format(job=title, other=self._title(min(self.costs[what] - over)))]
        if kind == "start":
            return [START.format(job=title), *([self.starts[what]] if what in self.starts else [])]
        lines = [(OTHERWISE if place else DO).format(job=title)]
        if what in URGENT:
            lines.append(DO_NOW)
        closer = next((job for job in closing if what in self.costs.get(job, ())), None)
        if closer:
            lines.append(DO_BEFORE.format(other=self._title(closer)))
        return lines + ([self.notes[what]] if what in self.notes else [])

    # --- asked ------------------------------------------------------------
    def speak(self, talking, here=None):
        """(sentences, whether it is about an answer). talking: V is in a conversation or a scene."""
        choices, current = self.open_choices(wait=talking), self.advice.read()
        open_ids = {job["id"] for job in current[0]} if current else set()
        line = self.answer(choices, open_ids) if choices else None
        if choices and talking and not line and self.no_harm(open_ids):
            line = LIKING
        if line or talking:
            if choices and not line:
                logging.info("Completionist | these answers are not on the list: %s", " | ".join(c["text"][:120] for c in choices))
            self.asked_at = float("-inf")
            return [line or (UNKNOWN if choices else NO_CHOICE)], True
        now = self.clock()
        self.asked = self.asked + 1 if now - self.asked_at <= OTHERWISE_S else 0
        self.asked_at = now
        return self.plan(current, here, self.asked), False

    def first(self):
        """The jobs in the order of the route, for a question asked in free words."""
        current = self.advice.read()
        if current is None:
            return []
        return [what for kind, what in self.steps(*self._still({job["id"]: job.get("objective") for job in current[0]}, current[1])) if kind == "do"]
