"""The side job "Spellbound": he recognises himself in the old Zetatech book (idea by m4mF, 2026-12-28).

The game mod (book.lua) reports each step: "found" in the stash, "locked" when the encrypted shard opens, "breach" when V
begins to crack it, "result" with the goals that were reached, "over" at the end of the job. The words are fixed
(persona.BOOK_LINES), so no request goes to Gemini. They wait until nobody speaks, and his other remarks wait for them.
"""

import logging
import re
import threading
import time

from persona import BOOK_LINES

GAP = "11_gap"  # the memory with the sentence in the middle of which he was switched off
# step: (wait before speaking, dropped if there was no quiet moment within)
WAIT_S = {"found": (1, 60), "locked": (6, 90), "result": (2, 300), "over": (5, 300)}
APART_S = 10     # between two of these lines
HOLD_S = 20      # so long his other remarks wait for a quiet moment as well
TALK_S = 600     # the talk is still about the book: "And how old are you?"
TRIES = 3        # so often he begins again if a conversation cuts him off

ABOUT = re.compile(r"\b(books?|b[uü]ch(es|er|ern|s)?|spell\w*|zauber\w*|grimoire|wizard\w*|zetatech|z?eta\s?tech|tablet|nix|malware|system collapse|spider|murphy)\b", re.I)
HIM = re.compile(r"\b(you|your|yourself|du|dich|dir|dein\w*)\b", re.I)
AGE = re.compile(r"\b(how old (are|were) you|how old you are|your age|wie alt (bist|warst) du|wie alt du( \w+)? bist|dein\w* alter)\b", re.I)
SAME = re.compile(r"\b(as old|so alt|genauso alt|gleich alt|gleichalt\w*|same (age|era|time|period|years)|older|älter|(der|die|das)?(selbe|gleiche)\w* (zeit|ära|alter|jahre\w*|epoche))\b", re.I)
NOTE = ("\n\nTHE BOOK OF SPELLS, only if the operator asks about it: in the job \"Spellbound\" the operator got hold of an old "
        "Zetatech tablet that netrunners call the Book of Spells. It feels strangely familiar to you, like something from your own "
        "time, and you cannot say why. {} Never name a year or an age for yourself, never claim that you were in it or that its author "
        "made you, and never give the code or a hint for the breach: that is the operator's to solve.")
LOCKED = "It is still encrypted, so you do not know what is in it."
READ = ("The operator has cracked it. It is the diary of a netrunner from the time of the DataKrash, who left the words "
        "\"Spider Murphy was here\" in a fortress of Zetatech's.")


class BookScene:
    def __init__(self, archie):
        self.archie = archie
        self.lock = threading.Lock()
        self.reset()
        self.spoke_at = float("-inf")

    def reset(self):
        """Another save is being loaded. What he is saying ends with it."""
        with self.lock:
            now = getattr(self, "saying", None)
            self.due, self.saying = [], None  # due: [step, key of the line, ready, until, reported, tries]
            self.spoke_at = float("-inf")
        if now and now[1] == self.archie.generation:
            self.archie.interrupt()

    def busy(self):
        now = time.monotonic()
        return bool(self.saying) or any(now - entry[4] <= HOLD_S for entry in list(self.due))

    def _line(self, step, event):
        """Which of the lines fits, or None."""
        progression = self.archie.progression
        if step == "found":
            return "found" if event.get("johnny") is True and progression.hears_johnny else "found_alone"
        if step == "over":
            return "over_signed" if event.get("cracked") is True else "over"
        if step != "result":
            return step if step in BOOK_LINES else None
        goals = event.get("goals")
        if not isinstance(goals, str):
            return None
        if "4" in goals:
            return "both" if "3" in goals and GAP in progression.memories() else "plans"
        return "malware" if "3" in goals else "haul" if "2" in goals else "money" if "1" in goals else "nothing"

    def observe(self, event):
        archie, step = self.archie, event.get("step")
        if not archie.progression.active or archie.progression.settling:
            return
        logging.info("Spellbound | %s %s", step, event.get("goals") or "")
        with self.lock:
            if step == "breach":  # V has not waited for his advice
                self.due = []
                return
            key = self._line(step, event) if step in WAIT_S else None
            if key is None or archie.player.volume <= 0:
                return
            if step in ("result", "over"):  # older news
                self.due = []
            now, (delay, longest) = time.monotonic(), WAIT_S[step]
            self.due.append([step, key, now + delay, now + longest, now, 0])

    def _finish(self, now):
        """True while he is speaking. Cut off by a conversation he begins again afterwards, but not after the stop key, a
        question or a warning."""
        entry, generation = self.saying
        archie = self.archie
        if generation == archie.generation and archie.occupied():
            return True
        self.saying, self.spoke_at = None, now
        if generation == archie.generation:
            archie.history.append(("user", "[You said this on your own, about the old book of spells.]"))
            archie.history.append(("model", BOOK_LINES[entry[1]]))
            archie.reactor.spoke()
        elif archie.game.conversation() == 2 and not archie.listening and entry[5] < TRIES and not self.due:
            self.due.append([*entry[:2], now + 2, now + WAIT_S[entry[0]][1], now, entry[5]])
        return False

    def tick(self):
        archie, now = self.archie, time.monotonic()
        with self.lock:
            if self.saying and self._finish(now):
                return
            for entry in [entry for entry in self.due if now > entry[3]]:
                logging.info("Spellbound | no quiet moment for \"%s\"", entry[0])
                self.due.remove(entry)
            if (not self.due or now < self.due[0][2] or now - self.spoke_at < APART_S or archie.occupied() or archie.game.conversation()
                    or not archie.game.in_free_roam(at_home=True) or not archie.reactor.peaceful()):
                return
            entry = self.due.pop(0)
            entry[5] += 1
            archie.cancel.clear()
            archie.reactor.spoke()
            archie.reactor.drop("shard")  # he has just spoken about it
            self.saying = (entry, archie.generation)
            archie.aside = (archie.generation, "book")  # makes way for a conversation, see Archie.hush()
            line = BOOK_LINES[entry[1]]
            logging.info("A.R.C.H.I.E. (Spellbound) | %s", line)
            archie.sentences.put((archie.generation, line, time.perf_counter()))

    def answer(self, question):
        """Is he as old as the book? Always the same words, or None if that is not the question."""
        if not self.archie.progression.book or not HIM.search(question):
            return None
        recent = time.monotonic() - self.spoke_at <= TALK_S
        if SAME.search(question) and (recent or ABOUT.search(question)) or recent and AGE.search(question):
            return BOOK_LINES["age"]
        return None

    def context(self, question):
        book = self.archie.progression.book
        if not book or not ABOUT.search(question):
            return ""
        return NOTE.format(READ if book >= 2 else LOCKED)
