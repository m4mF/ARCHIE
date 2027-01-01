"""Story scenes in which A.R.C.H.I.E. says nothing on his own.

The game reports most conversations as a scene, but not those in which V can still walk or
drive. Known ones are listed here by the job that starts them and the job that ends them.
Only remarks are held back: he still answers when asked, and still warns about low health
in a fight.
"""

import logging
import re

from telemetry import clean

# After the last of Claire's races: Sampson, then Claire at her truck and the drive to her garage.
CLAIRE = {
    "name": "Claire after The Big Race",
    "family": re.compile(r"^the beast in me\b", re.I),
    "starts": re.compile(r"^the beast in me\s*:.*(big race|gro(ß|ss)e rennen)", re.I),
    "ends": re.compile(r"^the beast in me$", re.I),
    # V finished the race instead of following Sampson: she speaks before the job counts as done.
    "talk": re.compile(r"\b(talk|speak|sprich|rede)\b", re.I),
    # The core was restarted, or a save from the middle of it was loaded.
    "resume": re.compile(r"\breturn to claire|\bzurück zu claire|\bkehre? zu claire", re.I),
}
# Johnny's memories: V is somebody else in another time, and A.R.C.H.I.E. does not exist there. No word at all, not even a
# warning or an answer. The game mod reports it (v45, "FLASHBACK"); the titles are for an older mod, see GameState.flashback().
FLASHBACK_JOBS = re.compile(r"^(never fade away|love like fire)$", re.I)

OTHER_JOB_S = 300     # the scene is left if V follows another job this long
LONGEST_S = 3600      # playing time; he never stays silent forever
JUST_ENDED_S = 60     # both jobs can end at once, in any order


class QuietScenes:
    def __init__(self, facts, clock, scene=CLAIRE):
        self.facts, self.clock, self.scene = facts, clock, scene
        self.active = self.loaded = False
        self.played = self.elsewhere = 0.0
        self.ended_at = float("-inf")
        self.last_tick = clock()

    def _tracked(self):
        return clean(self.facts.get("ACTIVE_QUEST").get("quest_title"))

    def _start(self, why):
        if self.active or self.clock() - self.ended_at < JUST_ENDED_S:
            return
        self.active, self.loaded = True, False
        self.played = self.elsewhere = 0.0
        logging.info("Quiet scene | %s: no remarks from now on (%s)", self.scene["name"], why)

    def _end(self, why):
        if self.active:
            logging.info("Quiet scene | over, remarks are back (%s)", why)
        self.active = False

    def loading(self):
        self.loaded = True

    def job(self, title, state):
        if state in ("Succeeded", "Failed"):
            if self.scene["ends"].search(title):
                self._end("job finished")
                self.ended_at = self.clock()
            elif self.scene["starts"].search(title):
                self._start("race finished")

    def journal(self, objective, raced):
        """The tracked job or its objective changed. raced: a race was on until now."""
        tracked = self._tracked()
        if self.loaded and tracked:
            self.loaded = False
            if not self.scene["ends"].search(tracked):
                self._end("another save, or an earlier point")
        if raced and self.scene["starts"].search(tracked) and self.scene["talk"].search(objective):
            self._start("talk after the race")
        elif self.scene["ends"].search(tracked) and self.scene["resume"].search(objective):
            self._start("save from the middle of it")

    def tick(self, paused):
        now = self.clock()
        passed, self.last_tick = now - self.last_tick, now
        if not self.active or paused:
            return
        self.played += passed
        tracked = self._tracked()
        self.elsewhere = self.elsewhere + passed if tracked and not self.scene["family"].search(tracked) else 0.0
        if self.elsewhere >= OTHER_JOB_S:
            self._end("the operator follows another job")
        elif self.played >= LONGEST_S:
            self._end("time limit")
