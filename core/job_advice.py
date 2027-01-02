"""Which job to take next, for questions like "what should I do next?".

The game mod (version 23) writes V's open jobs to jobs.json next to the event file. The rules here
pick one that costs V no other job; the language model only puts it into words. It is never told
why a job should wait, so it cannot give the story away.
"""

import json
import logging
import re
import time

from garage import ABOUT_VEHICLES
from telemetry import clean

JOB = (r"(?:missionen|mission|auftr[aä]ge?s?|jobs?|quests?|gigs?|nebenauftrag|nebenmission|hauptauftrag"
       r"|hauptmission|missions|assignments?|contracts?)")
NEXT = (r"(?:n[aä]chste[nrs]?|als n[aä]chstes|next|zuerst|first|jetzt|now|empfiehlst|empfehlen|empfehlung|sinnvoll\w*"
        r"|sollten?|sollen?|soll|should|recommend|suggest|advise|vorschlagen|schl[aä]gst|sicher\w*|safe)")
ABOUT_JOBS = re.compile(
    rf"\b{JOB}\b.*\b{NEXT}\b|\b{NEXT}\b.*\b{JOB}\b"
    r"|\bwas (?:soll|sollte|sollten|sollen|k[oö]nnte|k[oö]nnten|kann|machen|mache|tun|tue)\b(?: \w+){0,3} "
    r"(?:als n[aä]chstes|jetzt|zuerst)\b"
    r"|\bwas (?:steht|liegt|kommt) (?:als n[aä]chstes )?an\b|\bwas (?:kommt|machen wir) als n[aä]chstes\b"
    r"|\bwhat (?:should|do|shall|can|could) (?:i|we) (?:do|take|tackle|handle)(?: \w+)? (?:next|now|first)\b"
    r"|\bwhat(?:'s| is) next\b|\bwhere (?:should|do) (?:i|we) go next\b", re.I)
OTHER = re.compile(r"\b(?:ander\w*|sonst|stattdessen|alternativ\w*|else|other|another|instead|different)\b", re.I)
FOLLOW_UP_S = 90       # "something else, please" still belongs to the last question about jobs
ADVISED_S = 600        # the advice to mind the answers is not repeated for this long
MAX_AGE_S = 90         # the mod writes every 30 s
ORDER = ("side", "minor", "gig", "psycho", "main")

# A job on the left costs V the jobs on the right as long as these are not over. Each of them is
# reported by public guides and wikis (2.5 or earlier), none has been seen in the game by us yet.
COSTS = {
    "q304_netrunners": ("mq301_bomb",),               # I've Seen That Face Before leads straight into Firestarter
    "sq027_01_basilisk_convoy": ("mq001_scorpion",),  # With a Little Help from My Friends: I'll Fly Away
    "sq027_02_raffen_shiv_attack": ("mq001_scorpion",),   # Queen of the Highway: the same
    "q105_03_braindance_studio": ("mq006_rollercoaster",),  # Disasterpiece leads straight into the next one
    "q105_04_judys": ("mq006_rollercoaster",),        # Double Life itself, as long as V has not gone in, see LAST_DOOR
}
# Double Life is open at once when Disasterpiece ends, but V still stands outside Judy's door and can drive to Pacifica first. Seen by
# m4mF in the game, and in his events of 2027-01-01 (18:50:53 Double Life active, 18:51:48 free to go, 18:56 inside).
LAST_DOOR = ("q105_04_judys", "mq006_rollercoaster")
# Once the job on the left has begun, V cannot leave it any more and the one on the right is lost: no longer recommended.
TOO_LATE = {"q304_deal": "mq301_bomb"}
FINAL = {"02_sickness", "q307_before_tomorrow"}      # the ends of the story: everything else first
# Once begun they fail if V attends to something else for too long.
URGENT = {"sq004_riders_on_the_storm", "sq021_sick_dreams", "mq010_barry"}
# Here a wrong word in a conversation can cost V a later job, reported by public guides as well.
TALK = {
    "sq026_02_maiko", "sq026_03_pizza", "sq026_04_hiromi", "sq027_01_basilisk_convoy", "sq031_rogue", "sq011_kerry",
    "sq017_01_riot_club", "sq021_sick_dreams", "sq023_hit_order", "mq010_barry", "mq012_stud", "mq019_paparazzi",
    "q302_reed", "q304_netrunners", "sts_ep1_03", "sts_ep1_04", "sts_ep1_07", "sts_ep1_08", "sts_ep1_10"}
# Story jobs before he usually wakes up, not in known_jobs.json. For players who unlock him from the start.
PROLOGUE = {"the nomad", "the streetkid", "the corpo-rat", "the rescue", "the ripperdoc", "the ride", "the pickup",
            "the information", "the heist"}
# Nothing to do there at the moment. All wordings of the game's own objectives, in English and German.
WAITING = re.compile(
    r"^\W*(?:(?:wait|warte|keep busy|beschäftige dich)\b"
    r"|(?:complete other jobs|take care of other things|find something to do) until\b"
    r"|(?:widme dich anderen missionen|erledige andere dinge), bis\b"
    r"|leave [^.]{1,30} and wait\b|verlasse [^.]{1,30} und warte\b"
    r"|try talking to \w+ in a few hours\b|versuche in ein paar stunden\b)", re.I)

RULES = """If the operator asks what to do next, recommend exactly this one job, by its title, in natural words.
Never recommend, rank or name another open job, and never say that you followed a rule or a list. You do not know
what the job will bring: say nothing about its story, outcome or reward beyond the objective above."""


def plain(title):
    """Titles for comparison: the game writes "Gig: ..." and other apostrophes in some places."""
    return re.sub(r"^gig: ", "", clean(title).replace("\u2019", "'").casefold())


class JobAdvice:
    def __init__(self, event_files, known_path):
        self.paths = [p.with_name("jobs.json") for p in event_files]
        self.known = {i: job for i, job in json.loads(known_path.read_text(encoding="utf-8")).items()
                      if isinstance(job, dict)}
        self.asked_at = float("-inf")
        self.advised = {}        # id -> when he last added the advice to mind the answers
        self.route = None        # gives the order of the completionist's route while that is switched on
        self.suggested = []      # since the last question that was not a follow-up

    def read(self):
        """(open jobs, ids of jobs that are over), or None without a current list."""
        newest = None
        for path in self.paths:
            try:
                data = json.loads(path.read_bytes().decode("utf-8", "replace"))
                if newest is None or data["written_at"] > newest["written_at"]:
                    newest = data
            except (OSError, ValueError, KeyError, TypeError):
                continue  # not there, or caught in the middle of writing
        if not newest or not abs(time.time() - newest["written_at"]) <= MAX_AGE_S or "over" not in newest:
            return None
        listed = newest.get("open")
        jobs = [job for job in (listed if isinstance(listed, list) else [])
                if isinstance(job, dict) and job.get("id") in self.known]
        return jobs, set(str(newest["over"]).split())

    def sensitive(self, title):
        """Is this tracked job one in which a wrong answer can cost a later one? Not if he has just said so."""
        title = plain(title)
        ids = {name for name, job in self.known.items() if plain(job["title"]) == title}
        if not ids:  # the game runs in another language
            ids = {job["id"] for job in (self.read() or ((),))[0] if plain(job.get("title")) == title}
        return any(name in TALK and time.monotonic() - self.advised.get(name, float("-inf")) > ADVISED_S for name in ids)

    def story(self, title):
        """Does this tracked job tell a story? True for main and side jobs, not for gigs, cyberpsychos and scanner jobs."""
        title = plain(title)
        if title in PROLOGUE:
            return True
        kinds = {job["kind"] for job in self.known.values() if plain(job["title"]) == title}
        if not kinds:  # the game runs in another language
            kinds = {self.known[job["id"]]["kind"] for job in (self.read() or ((),))[0] if plain(job.get("title")) == title}
        return bool(kinds & {"main", "side", "minor"})

    def rank(self, jobs, over):
        """(jobs to recommend, best first; ids of those that should wait)"""
        gone = {TOO_LATE.get(job["id"]) for job in jobs} | ({LAST_DOOR[1]} if LAST_DOOR[0] in over else set())
        jobs, over = [job for job in jobs if job["id"] not in gone], over | gone
        endangered = {victim for victims in COSTS.values() for victim in victims}
        order = list(self.known)
        wait = {job["id"] for job in jobs if set(COSTS.get(job["id"], ())) - over}
        wait |= {job["id"] for job in jobs if job["id"] in FINAL}

        def key(job):
            name = job["id"]
            idle = bool(WAITING.match(str(job.get("objective") or "")))
            first = 0 if name in URGENT else 1 if name in endangered else 2
            return idle, first, ORDER.index(self.known[name]["kind"]), order.index(name)
        return sorted((job for job in jobs if job["id"] not in wait), key=key), wait

    def context(self, question, tracked="", mind_words=True):
        """Extra lines for the prompt, or '' if the question is not about the next job.
        mind_words: False if the operator has switched off the advice to mind the answers."""
        now = time.monotonic()
        about = bool(ABOUT_JOBS.search(question))
        other = bool(OTHER.search(question)) and now - self.asked_at <= FOLLOW_UP_S
        if not (about or other) or ABOUT_VEHICLES.search(question):
            return ""
        self.asked_at = now
        if not other:
            self.suggested = []
        current = self.read()
        if current is None:
            logging.info("Job advice | no current list of open jobs (needs game mod v23)")
            return "\nOPEN JOBS: no data. Say so if the operator asks what to do next, and never guess a job."
        jobs, wait = self.rank(*current)
        if self.route:
            route = self.route()
            jobs.sort(key=lambda job: route.index(job["id"]) if job["id"] in route else len(route))
        rest = [job for job in jobs if job["id"] not in self.suggested]
        logging.info("Job advice | %d open jobs, %d of them should wait", len(current[0]), len(wait))
        if not rest:
            if self.suggested:
                return "\nOPEN JOBS: there is no other one you would recommend right now. Say so, name none."
            if wait:
                return ("\nOPEN JOBS: only such as should wait. Advise the operator to look for unfinished business in "
                        "the city first, such as a call to a fixer, and to leave the big matters for last. Name none.")
            return "\nOPEN JOBS: none. Suggest asking a fixer for work."
        job = rest[0]
        self.suggested.append(job["id"])
        title = self.known[job["id"]]["title"]
        logging.info("Job advice | recommends %s (%s)", title, job["id"])
        lines = [f'\nTHE JOB YOU RECOMMEND NEXT: "{title}".']
        objective = clean(job.get("objective"))
        if objective:
            lines.append(f'Its objective: "{objective}".')
        if job["id"] in URGENT:
            lines.append("It should not be kept waiting.")
        if mind_words and job["id"] in TALK:
            self.advised[job["id"]] = now
            lines.append("Add one short, dry, general piece of advice to mind their answers in conversation, in your own "
                         "words, for example: \"Do mind your answers, Sir. It could be rather unfortunate to upset your "
                         "interlocutor.\" Never say whom, what about, or what might happen.")
        if tracked and any(clean(j.get("title")) == tracked for j in current[0] if j["id"] in wait):
            lines.append("The job the operator tracks at the moment can wait: you would leave that one for later. "
                         "You may say so, as a hunch without a reason.")
        return "\n".join(lines) + "\n" + RULES
