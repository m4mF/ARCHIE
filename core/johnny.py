"""What A.R.C.H.I.E. makes of the conversations between V and Johnny.

The game mod (johnny.lua) hands over a conversation when it is over, word for word, in the language of the game. He gives
his thoughts once. Of most conversations he only says that he has some, and tells them when V asks by voice or with the shard key
(m4mF, 2027-01-01). Two he tells by himself: the first he ever hears, and the two talks around the visit in the motel. They come from what was said and from nothing else: the core knows no list of
jobs or endings, so it cannot give anything away.
"Voices Carry", how he learns to hear Johnny, is the first of them ("first" in the event, see voices.lua): he tells how he
built his neural interface (persona.INTERFACE_LINES), and then what he thinks of the very conversation he built it from.
"""

from collections import deque
import logging
import random
import re
import threading
import time

from persona import (FAMILIAR_LINES, INTERFACE_LINES, JOHNNY_ARASAKA, JOHNNY_ARASAKA_LINES, JOHNNY_BEFORE, JOHNNY_BRIDGE, JOHNNY_GERMAN,
                     JOHNNY_GLITCH, JOHNNY_GRAVE, JOHNNY_GRAVE_LINES, JOHNNY_LENGTH, JOHNNY_LINES, JOHNNY_MIKOSHI, JOHNNY_MOTEL, JOHNNY_ONE_OF_TWO, JOHNNY_ORIGIN,
                     JOHNNY_OFFERED_FORM, JOHNNY_OFFERED_GERMAN, JOHNNY_OFFERED_RULES, JOHNNY_OFFERS,
                     JOHNNY_RULES, JOHNNY_SECOND_LENGTH, JOHNNY_TWICE)
from telemetry import clean
from text_tools import clean_for_speech

WAIT_S = 600       # so long he keeps his thoughts for a moment in which V is free
OFFER_S = 180      # so long after a conversation he may still say that he has thoughts on it. Asked, he tells them later as well
ASK_S = 600        # so long the shard key, and a plain "tell me", are meant for them
JUST_S = 30        # and so long a mere "yes, please"
JOINS_S = 600      # a conversation he has not offered anything on yet belongs to the next one
LEAST_WORDS = 60   # of a conversation that may be worth it. What is longer and still only banter, the language model recognises
BREATH_S = 2       # he does not start the second Johnny is done
LIMIT_S = 20       # for the language model
PATIENCE_S = 9     # before the second model is asked as well: this one may think first
THINKING = "medium"  # it is rare and worth it. Everything else he says uses the level from config.json
MAX_TOKENS = 3000  # including what the model thinks
DRAFTS, DRAFTING_S = 4, 16  # so many attempts, none begun after so many seconds
LONGEST = 24       # words in a sentence, he is asked for 20
MAX_WORDS = 120    # the prompt asks for 75
SENTENCE_PAUSE_S = 0.45
PART_PAUSE_S = 1.6   # between two conversations
WHO = {"Johnny": "MR. LINDER", "V": "THE OPERATOR", "Other": "SOMEBODY ELSE"}
ABOUT = re.compile(r"\b(john+(y|ie|i)|joh?ni|silver\s?hand\w*|silber\s?hand\w*|linder|konstrukt\w*|construct\w*|"
                   r"conversation|gespräch\w*|unterh[aä]lt\w*|you (two )?hear|gehört|hörst)\b", re.I)
# He knows nothing of the future, and he must not sound as if he did
FORETELLS = re.compile(r"\b(you (will|'ll) (regret|remember|thank|need|see|find|have to)|will (decide|determine|change|matter|cost|come back)"
                       r"|(decide|determine|seal)s? (your|his|our) (fate|future)|(do not|don't|cannot) (think|believe) (that )?(he|she|they|you) will|ending|the end of (this|the) story|in the end you)\b", re.I)
# m4mF's scene: after "Automatic Love" they may speak of Mikoshi, but only if V asks. So he goes by the word itself, which
# every translation keeps or writes in its own letters. johnny.lua knows the same.
MIKOSHI = re.compile(r"mikoshi|микоши|мікоші|ミコシ|神輿|神舆|미코시|ميكوشي|มิโคชิ", re.I)
ARASAKA = re.compile(r"arasaka|арасак|アラサカ|荒坂|아라사카|أراساكا|อาราซากะ", re.I)
# The game does not hand over every word of V's: he once told m4mF that he had answered nothing, which was wrong
SILENT = re.compile(r"\b(you|sir|v)\b[^.!?]{0,40}\b((did not|didn't|never|have not|haven't|had not|hadn't|would not|wouldn't) (\w+ )?(answer|reply|respond|say|speak|object)\w*"
                    r"|(answered|said|replied|gave|offered) (him |me )?(none|nothing|no (answer|reply|response|word|objection))|(kept|stayed|remained|were|fell|are) (quiet|silent)|let (it|that|him|his \w+) (hang|pass|stand))"
                    r"|\byour silence\b|\bin the silence of\b|\b(unanswered|without (an answer|a reply|a word))\b|\bno (answer|reply|response) (from|of) you", re.I)
UNSAID = (MIKOSHI, re.compile(r"soul\s?killer", re.I))  # he must not bring these up himself
# What the language model reaches for when it wants to sound deep. Allowed if they said it themselves
FLOWERY = re.compile(r"\b(vaults?|abyss|echo(es|ed|ing)?|shadows?|tapestry|symphony|labyrinth|whispers?|void|tether\w*|crucible|ghosts?|haunt\w*|souls?"
                     r"|testament|profound\w*|etched|woven)\b", re.I)
# So a device would speak (m4mF's log of 2026-12-27, 15:28). He was brought up by a person and has a view
DEVICE = re.compile(r"\b((built|made|designed|programmed|created|trained|engineered) (me )?(to|for)|process(es|ed|ing)?|inputs?|outputs?|transactions?|parameters?"
                    r"|protocols?|my (own )?(records?|functions?|programming|circuits|systems|data(base)?)|(possess|have) no (other |further )?(records?|data)"
                    r"|not (for me |mine |my place )?to judge|do not judge|cannot judge|engineered)\b", re.I)
ORIGIN = re.compile(r"\b(arasaka|they|people who) (built|made|created|designed) me\b|\bi was (built|made|created|designed)\b|\b(built|made) me\b", re.I)
# He was never in Mikoshi, and what was done to others there was not done to him
CLAIMS = re.compile(r"\b(did|done|does|happened) to me\b|\b(built|made|created) (me )?(inside|in|within|behind|there)\b|\b(their|those|these|its) (labs?|walls|laborator\w+)\b"
                    r"|\bI (know|remember) (how|what)\b[^.!?]*\b(there|mikoshi|minds?)\b", re.I)
SWEARS = re.compile(r"\b(\w*fuck\w*|bitch\w*|\w*shit\w*|\w*cunt\w*|bastards?|arse\w*|ass(hole)?s?)\b", re.I)
GLOOM = re.compile(r"\b(no (safe|way|escape|return|turning back)|(you|we) must|caution|cannot be (stopped|undone)|nothing remains|los(e|ing) (yourself|oneself)|(left|carry|leaves?) [^.!?]*alone|burden|eras(e|es|ing|ure)|tak(es|ing) you over|piece by piece|terrible|trap|dangerous|perilous|precarious|ruin|nowhere|leave you behind|on our own|worse place|no clear path)\b|\b(this|that|the) conversation\b|\bthe core of\b", re.I)
STIFF = re.compile(r"\b(assess\w*|reconcil\w*|contradict\w*|hypocri\w*|predicament|facilit\w*|quantif\w*|acknowledg\w*|parallels?|perspectives?|convictions?|lethal"
                   r"|possess\w*|existence|circumstances?|confront\w*|intent(ions?)?|genuine|terrifying|realization|corporations?|operat(or|ive)s?"
                   r"|cynical|disregard|gravity|depart(s|ed)|abduct\w*|sincerity|tyranny|savior|fragile|cooperation|agenda|proxy)\b", re.I)
SAID_SO = re.compile(r"^You (said|told|asked)( (that|it|this|so|him|to|Mr\. Linder))+(,? Sir)?(\.|,? [\"\u201c][^\"\u201d]*[\"\u201d]\.?)\s+", re.I)  # that has just been said
VISIT = ("[THE OPERATOR AND MR. LINDER ARE ALONE]", "[THE VISITOR IS THERE. She and the operator speak ALOUD]", "[THE VISITOR IS GONE. The two are alone again]")
FORM = re.compile(r"^\W*LINE\W*:\s*(?P<line>.*?)\s*(^\W*WORDS\W*:\s*(?P<words>.*?)\s*)?^\W*THOUGHTS\W*:\s*(?P<text>.+)", re.I | re.S | re.M)
# Two conversations that belong together, with somebody else in between, see voices.lua
HALVES = ("THE FIRST CONVERSATION, and what was said to the operator right after it:\n", "\n\nTHE SECOND CONVERSATION, a few minutes later:\n")
OFFERED_FORM = re.compile(r"^\W*WEIGHT\W*:\W*(?P<weight>\w+).*?^\W*LINE\W*:\s*(?P<line>.*?)\s*^\W*THOUGHTS\W*:\s*(?P<text>.+)", re.I | re.S | re.M)
LIGHT = re.compile(r"^\W*WEIGHT\W*:\W*LIGHT\b", re.I | re.M)
LATER = "[A LITTLE LATER]"
RETELLS = re.compile(r"^\W*(?:sir\W+)?(?:when |after |as )?you (?:just |once )?(?:said|asked|told|answered|spoke|mentioned|called|replied)\b", re.I)
# V wants to hear them: names the thoughts or the conversation. Then what may mean them as well, and what only counts as an answer to the offer
ASKS = re.compile(r"\b(?:deine?n?|your) (?:gedanken?|thoughts?)\b|\b(?:was|wie|what|how)\b.*\b(?:denk\w*|dacht\w*|h[aä]lts\w*|meins\w*|think|thought|make|made)\b"
                  r".*\b(?:johnny|linder|silverhand|gespr[aä]ch\w*|unterhaltung|conversation)\b", re.I)
TELLS = re.compile(r"^\W*(?:(?:archie|ja|yes|okay|ok|na|dann|also|well|so|gut|bitte|please|and|und)\W+)*(?:erz[aä]hl\w*|schie(?:ß|ss) los|leg los|lass (?:mal |sie |es )?h[oö]r\w*"
                   r"|raus damit|ich h[oö]re(?: zu)?|sag(?:s| es)?(?: mir| schon| mal)*|was (?:denkst|dachtest|h[aä]ltst|meinst|sagst) du|was ist es|was sind sie"
                   r"|tell me|go (?:ahead|on)|let(?:'s| us| me) hear\w*|i(?:'m| am) listening|what do you (?:think|make)|what is it|what are they|out with it|speak)"
                   r"(?:\W+(?:mal|mir|doch|schon|es|sie|dazu|davon|dar[uü]ber|denn|bitte|archie|then|please|it|of|them|that|about))*\W*$", re.I)
YES = re.compile(r"^\W*(?:ja|jo|jep|gern\w*|klar|sicher|bitte|okay|ok|yes|yeah|yep|sure|please|und|and|nur zu|unbedingt|mach)(?:\W+(?:bitte|gern\w*|doch|archie|please|klar))*\W*$", re.I)
NO_LINE = re.compile(r"^\s*\[.*\]\s*$")  # "[Stand]" is something V does, not something V says
ATTEMPTS, AGAIN_S = 3, 20  # for a grave one it is worth asking the language model again
OPENING_S = 44     # about so long he tells of the interface before his thoughts begin
FAMILIAR = "09_familiar"  # the memory of "Automatic Love", he tells it right here
RECALL = "05_recall"      # the same for "Search and Destroy", after both conversations
MEMORY_S = 17
MEMORY_LINE_PAUSE_S = 1.2
MEMORY_PAUSE_S = 2.5
TWICE_S = 45       # about so much longer he speaks of two conversations
GRAVE_REST_S = 60  # nothing else straight after it
AFTERWARDS_S = 25  # no memory comes back in the moment after Johnny's words, there may be thoughts on them first
HEARS_NOTE = ("\n\nMR. LINDER'S VOICE: since you built a neural interface for that channel, you hear what Mr. Linder and V say to each other. Neither says it "
              "aloud, it takes place in V's head, and before the interface you heard neither side of it. You hear only the words "
              "they address to each other, never what either of them merely thinks. You cannot speak to him, and he does not hear "
              "you through this channel. Never claim more, and never claim that he knows nothing of you. This goes before any "
              "older record that says you know of him only what V tells you.")


def spoken(lines, others=False):
    """The conversation as the language model gets it. If somebody else turns up at the end (a knock at the door) and Johnny
    hardly says another word, it ended there: what followed would only tempt it to tell of that. others: that is part of it here."""
    talk = []
    for line in lines:
        who, _, words = line.partition(": ") if isinstance(line, str) else ("", "", "")
        if who in WHO and clean(words) and not NO_LINE.match(words):
            talk.append((who, clean(words, 600)))
    names = [who for who, _ in talk]
    for at, who in enumerate(names if not others else ()):
        if who == "Other" and names[:at].count("Johnny") >= 3 and "V" in names[:at] and names[at:].count("Johnny") <= 2:
            del talk[at:]
            break
    return [f"{WHO[who]}: {words}" for who, words in talk]


def with_visitor(talk):
    """The first conversation in three parts, so that nobody mistakes what V says to the visitor for a word to Johnny. None: nobody came."""
    lines = talk.splitlines()
    others = [at for at, line in enumerate(lines) if line.startswith("SOMEBODY ELSE: ")]
    if len(others) < 2 or not any(line.startswith("THE OPERATOR: ") for line in lines[:others[0]] + lines[others[-1] + 1:]):
        return None
    begin, end = others[0], others[-1] + 1
    there = [line.replace("SOMEBODY ELSE: ", "THE VISITOR: ", 1).replace("THE OPERATOR: ", "THE OPERATOR, ALOUD: ", 1) for line in lines[begin:end]]
    parts = zip(VISIT, (lines[:begin], there, lines[end:]))
    return "\n".join(line for title, part in parts if part for line in (title, *part))


def _repeats(text, before):
    """Four words in a row that he has just said, or None."""
    runs = [{tuple(words[at:at + 4]) for at in range(len(words) - 3)} for words in
            (re.findall(r"[\w']+", part.lower()) for part in (text, before))]
    again = sorted(runs[0] & runs[1])
    return " ".join(again[0]) if again else None


def _stems(text):
    """The longer words, so far that "doin'" and "doing" are the same."""
    return {word[:4] for word in re.findall(r"\w+", text.lower()) if len(word) >= 4}


def _words(text):
    return set(re.findall(r"\w+", text.lower()))


def flaws(text, line, talk, before="", visitor=False):
    """What is wrong with the way he puts it, as hints for the next draft. Better than nothing it still is."""
    mine = [_words(said.partition(": ")[2]) for said in talk.splitlines() if said.startswith("THE OPERATOR: ")]
    picked = _words(line or "")
    if mine and not (picked and any(len(picked & words) * 2 >= len(picked) for words in mine)):
        yield ("LINE has to be a line of THE OPERATOR, word for word" + (", said to Mr. Linder and not to the visitor" if visitor else "")
               + ", and your thoughts have to begin with it")
    if CLAIMS.search(text):
        yield "you were never in that place, and you do not know what is done there. Say nothing about where you come from"
    if ORIGIN.search(text):
        yield "do not say who made you"
    if SWEARS.search(text):
        yield "do not repeat a swear word"
    for pattern, hint in ((DEVICE, "you sound like a device. Speak as somebody with a view of your own, and say where you stand"),
                          (GLOOM, "no warnings, no doom and no words about the conversation as such. The operator knows how bad it is. Speak of the two of them and of what you think"),
                          (STIFF, "too stiff. Say it in everyday words"), (FLOWERY, "too flowery. Use everyday words")):
        found = [word.group() for word in pattern.finditer(text) if word.group().lower() not in talk.lower()]
        if found:
            yield f'{hint} ("{found[0]}")'
    if before and len(text.split()) < 28:
        yield "too short. Say also what Mr. Linder replied to that line, and whether you believe him"
    if (visitor or before) and not re.search(r"\bLinder\b", text):
        yield "Mr. Linder is missing. What the operator said to him is the heart of it, and he has to be named"
    if visitor and re.search(r"\b(she|her|hers)\b", re.split(r"\bMiss Arasaka\b", text)[0], re.I):
        yield 'nobody knows who "she" is. Name Miss Arasaka first'
    again = _repeats(text, before)
    if again:
        yield f'you have just said that before ("{again}"). Find another thought and other words'
    if not re.search(r"\b(I|me|my)\b", text):
        yield "that is a summary of the conversation. The operator was there. Say what you yourself think of that one line"
    if max(len(sentence.split()) for sentence in re.split(r"(?<=[.!?])\s+", text)) > LONGEST:
        yield "the sentences are too long. Make several short, plain ones of each"


def shortcoming(*args, **more):
    return next(flaws(*args, **more), None)


def aloud(words, thoughts):
    """First V's line, quoted, so that V knows which one he means and nobody takes it for his own. Then what he thinks of it. Gemini
    alone kept forgetting the first part."""
    words = " ".join(words.split()).strip(" \"'\u201c\u201d*")
    if not words or len(words.split()) > 16 or SWEARS.search(words):
        return thoughts
    thoughts = SAID_SO.sub("", thoughts, count=1).strip() or thoughts
    asked = words.endswith("?")
    return f'You {"asked" if asked else "said to"} Mr. Linder, "{words}{"" if words[-1] in ".!?" else "."}" {thoughts}'


def quote_in_german(german, words, text):
    """The subtitle for the sentence that aloud() put in front."""
    words = " ".join(words.split()).strip(" \"'\u201c\u201d*")
    quoted = re.match(r'You (asked|said to) Mr\. Linder, "' + re.escape(clean_for_speech(words)) + r'\.?"', text)
    theirs = german.find(words) or german.find(words + ".")
    if quoted and theirs:
        theirs = theirs.strip(" \"'\u201e\u201c\u201d")
        start = "Sie haben Mr. Linder gefragt" if quoted[1] == "asked" else "Sie haben zu Mr. Linder gesagt"
        german.remember(quoted[0], f'{start}: \u201e{theirs}{"" if theirs[-1] in ".!?" else "."}\u201c')


class JohnnyThoughts:
    said_last = None  # the offer

    def __init__(self, archie):
        self.archie = archie
        self.lock = threading.Lock()
        self.earlier = deque(maxlen=3)  # his own thoughts
        self.spoke_at = float("-inf")   # Johnny
        self.ticked = time.monotonic()
        self._clear()

    def _clear(self):
        self.last = None         # the last conversation, for questions about it
        self.due = None          # (conversation, first, attempts so far)
        self.until = self.not_before = 0
        self.free_since = None
        self.opening = None      # (what was due, generation, until when) while he tells of the interface
        self.rest_until = 0
        self.held = False        # the mod waits for his last word with "This Must Be the Place"
        self.thinking = False
        self.glitch = False      # the second of two conversations began with the Relic playing up
        self.joined = None       # the memory he tells along with it, an Announcement
        self.ready = None        # the last conversation he has thoughts on, see _new_offer()
        self.shard_at = float("-inf")
        self.earlier.clear()

    def reset(self):
        """Another save is being loaded."""
        with self.lock:
            self._clear()

    def observe(self, event):
        lines = event.get("lines")
        counts = [event.get(key) for key in ("by_johnny", "by_v", "by_others")]
        if not isinstance(lines, list):
            logging.info("Johnny | %s lines by him, %s by V, %s by others: only a remark", *counts)
            return
        waits = event.get("waits") is True
        before = spoken(event["before"], others=True) if isinstance(event.get("before"), list) else []
        talk = spoken(lines, others=waits)
        first = event.get("first") if event.get("first") in INTERFACE_LINES else None
        logging.info("Johnny | a conversation: %s lines by him, %s by V, %s by others%s", *counts,
                     f". Voices Carry: {first}" if first else "")
        if before:
            logging.info("Johnny | together with the one before it, %s lines", len(before))
        if talk and waits:  # only the first half: for questions about it, his thoughts come after the second
            logging.info("Johnny | no thoughts yet, the next conversation belongs to it")
            with self.lock:
                self.last = HALVES[0] + "\n".join(talk)
                self.due = None
        elif talk:
            with self.lock:
                if first:
                    self.archie.progression.hears_johnny = True
                self.last = "\n".join(talk)
                self.held = self.held or event.get("held") is True
                self.glitch = event.get("glitch") is True
                if before:
                    self.last = HALVES[0] + "\n".join(before) + HALVES[1] + self.last
                if first or before:
                    self.due, self.until, self.not_before, self.ready = (self.last, first, 0), time.monotonic() + WAIT_S, 0, None
                else:
                    self._new_offer(event.get("sure") is True)

    def _new_offer(self, sure):
        """Thoughts on this conversation are worth preparing. What he never came to offer belongs to it: nothing gets lost."""
        now, before = time.monotonic(), self.ready
        if before and not (before["offered"] or before["told"]) and before["text"] != "" and now - before["at"] < JOINS_S:
            self.last = f"{before['talk']}\n{LATER}\n{self.last}"
            sure = sure or before["grave"]
            logging.info("Johnny | together with the one before it, on which nothing was said yet")
        elif len(self.last.split()) < LEAST_WORDS:
            logging.info("Johnny | too short a talk for thoughts on it")
            self.ready = None
            return
        # text: None = not thought of yet, "" = only banter. offered: when. generation: of the offer, to see if it was cut off
        self.ready = {"talk": self.last, "at": now, "text": None, "grave": bool(sure or MIKOSHI.search(self.last)), "tries": 0, "busy": False,
                      "wait": 0, "offered": None, "generation": None, "told": False}

    def busy(self):
        """His thoughts are the next thing he says, or have only just been said. Other remarks wait for them."""
        return self.archie.progression.hears_johnny and (bool(self.due or self.opening or self.thinking) or self.speaking()
                                                         or time.monotonic() < self.rest_until)

    def speaking(self):
        """He is in the middle of it. Only a conversation or a call comes first, and then he goes on, see _make_way()."""
        archie = self.archie
        return (archie.aside == (archie.generation, "johnny")
                and bool(archie.answering or archie.player.busy() or not archie.sentences.empty()))

    def lingers(self):
        return self.busy() or self._may_offer(time.monotonic()) or self.archie.progression.hears_johnny and time.monotonic() - self.spoke_at < AFTERWARDS_S

    def _wanted(self):
        archie = self.archie
        return (archie.reactor.s["enabled"] and archie.reactor.s["johnny"] is not False and archie.progression.active
                and archie.player.volume > 0)

    def _back(self, due, wait=0):
        """Not said yet: later. Unless there is another conversation by now, or another save."""
        with self.lock:
            if not self.due and self.last == due[0]:
                self.due, self.not_before = due, time.monotonic() + wait

    def tick(self):
        archie, now = self.archie, time.monotonic()
        waited, self.ticked = now - self.ticked, now
        if archie.player.held and self.speaking():  # a call: the time does not count
            self.rest_until += waited if self.rest_until else 0
            if self.opening:
                self.opening = (*self.opening[:2], self.opening[2] + waited)
        if archie.game.johnny():
            self.spoke_at = now
        with self.lock:
            if self.joined and archie.announcement is not self.joined:
                self.joined = None
            if self.opening:
                due, generation, until = self.opening
                if generation != archie.generation:  # cut off: he says this only once, so from the beginning
                    self.opening = None
                    self.due, self.until = self.due or due, now + WAIT_S
                elif now > until:
                    self.opening = None
            if not self.due:
                self._tick_offer(now)
                # Also if he was cut off or is switched off: the memory then comes back the usual way.
                if (self.held and not (self.thinking or self.opening or self.joined or archie.answering)
                        and archie.sentences.empty() and not archie.player.busy()):
                    self.held = False
                    archie.subtitles.told()
                return
            if now > self.until or not self._wanted():
                logging.info("Johnny | no thoughts on it (%s)", "no free moment" if now > self.until else "switched off")
                self.due = None
                return
            if (now < self.not_before or not archie.progression.hears_johnny or archie.server_scene.busy() or archie.occupied()
                    or not archie.game.in_free_roam(at_home=True) or not archie.reactor.peaceful()):
                self.free_since = None
                return
            self.free_since = self.free_since or now
            if now - self.free_since < BREATH_S:
                return
            due, self.due, self.free_since, self.thinking = self.due, None, None, True
        threading.Thread(target=self._think, args=(due, archie.generation), daemon=True).start()

    def _memory(self, due):
        """(name, lines and pauses) of the memory whose time it is, or None. If the mod holds the job back, always: it reports the
        job only once he is done here."""
        progression = self.archie.progression
        name = RECALL if due[0].startswith(HALVES[0]) else FAMILIAR if due[1] else None
        if (name not in progression.story or progression.s["announcements"] is False or self.archie.announcement
                or not (self.held or name in progression.pending())):
            return None
        if name == FAMILIAR:
            return name, FAMILIAR_LINES
        lines = []
        for line in self.archie.memories.lines(name):
            lines += [MEMORY_LINE_PAUSE_S, line] if lines else [line]
        return name, lines

    def _think(self, due, generation):
        archie = self.archie
        talk, first, attempts = due
        grave = bool(first or MIKOSHI.search(talk) or talk.startswith(HALVES[0]))
        archie._busy(1)
        try:
            opening = [" ".join(line for line in INTERFACE_LINES[first] if isinstance(line, str))] if first else []
            text = (self._each(talk, generation, opening) if talk.startswith(HALVES[0])
                    else self._compose(talk, generation, grave, before=opening))
            if not text and grave and attempts + 1 < ATTEMPTS:
                return self._back((talk, first, attempts + 1), AGAIN_S)
            text = text or random.choice(JOHNNY_LINES if not grave else JOHNNY_ARASAKA_LINES if ARASAKA.search(talk)
                                         else JOHNNY_GRAVE_LINES)
            if (generation != archie.generation or archie.listening or archie.answering > 1 or archie.player.paused
                    or archie.player.busy() or not archie.sentences.empty() or archie.game.conversation()):
                logging.info("Johnny | thoughts postponed, the conversation comes first")
                return self._back(due)
            self._say(text, generation, due, grave)
        finally:
            self.thinking = False
            archie._busy(-1)

    def _each(self, talk, generation, opening=()):
        """One conversation after the other, with a bridge. If nothing comes of one of them, the other stands alone."""
        first, _, second = talk[len(HALVES[0]):].partition(HALVES[1])
        parted = with_visitor(first)
        one = self._compose(parted or first, generation, True, (JOHNNY_MOTEL if parted else "") + JOHNNY_ONE_OF_TWO.format("first")
                            + (JOHNNY_LENGTH if parted else JOHNNY_SECOND_LENGTH), opening, visitor=bool(parted))
        two = self._compose(second, generation, True, JOHNNY_ONE_OF_TWO.format("second") + JOHNNY_SECOND_LENGTH, [*opening, *([one] if one else [])])
        if two and ARASAKA.search(second):
            two += " " + JOHNNY_ORIGIN
        return (JOHNNY_TWICE, one, JOHNNY_GLITCH if self.glitch else JOHNNY_BRIDGE, two) if one and two else one or two

    def _gravity(self, talk):
        """The rules for a grave conversation, with his own past only as far as it was touched."""
        mikoshi = MIKOSHI.search(talk)
        if not mikoshi and not ARASAKA.search(talk):
            return JOHNNY_GRAVE
        return JOHNNY_GRAVE + JOHNNY_ARASAKA + (JOHNNY_MIKOSHI if mikoshi else "")

    # --- thoughts he only offers --------------------------------------------
    def _may_offer(self, now):
        ready = self.ready
        return bool(ready and ready["text"] and not ready["offered"] and not ready["told"] and now - ready["at"] < OFFER_S)

    def _tick_offer(self, now):
        """Called with the lock held. First he thinks, in the background. Then he says that he has thoughts, in the first free moment."""
        archie, ready = self.archie, self.ready
        if not ready or ready["told"] or not archie.progression.hears_johnny or not self._wanted():
            return
        if ready["text"] is None and not ready["busy"] and ready["tries"] < ATTEMPTS and now >= ready["wait"]:
            ready["busy"] = True
            threading.Thread(target=self._prepare, args=(ready,), daemon=True).start()
        if ready["offered"] and ready["generation"] != archie.generation and now - ready["offered"] < 6:
            ready["offered"] = None  # cut off before V could have understood it
        free = (self._may_offer(now) and not archie.server_scene.busy() and not archie.occupied() and archie.game.in_free_roam(at_home=True)
                and archie.reactor.peaceful() and now - self.spoke_at > BREATH_S)
        self.free_since = (self.free_since or now) if free else None
        if not free or now - self.free_since < BREATH_S:
            return
        line = random.choice([line for line in JOHNNY_OFFERS if line != self.said_last])
        self.said_last, ready["offered"], ready["generation"], self.free_since = line, now, archie.generation, None
        logging.info("A.R.C.H.I.E. (has thoughts on Johnny) | %s", line)
        archie.cancel.clear()
        archie.reactor.spoke()
        archie.history.append(("user", "[You overheard a conversation between the operator and Mr. Linder, and offered your thoughts on it.]"))
        archie.history.append(("model", line))
        archie.aside = (archie.generation, "offer")
        for sentence in self._sentences(line):
            archie.sentences.put((archie.generation, sentence, time.perf_counter()))

    def _prepare(self, ready):
        """The words are there before he offers them, so that he can answer at once."""
        try:
            text = self._compose(ready["talk"], None, ready["grave"], offered=True)
        except Exception:  # noqa: BLE001 - another attempt
            logging.exception("Johnny | no thoughts")
            text = None
        with self.lock:
            ready["tries"] += 1
            if text is None and ready["tries"] >= ATTEMPTS:
                logging.info("Johnny | nothing came of it, so he offers nothing")
            ready.update(text=text, busy=False, wait=time.monotonic() + AGAIN_S)

    def shard_opened(self):
        """From now on the shard key means that shard."""
        self.shard_at = time.monotonic()

    def _open(self, seconds):
        """Has he offered his thoughts no longer ago than that, and V has not opened a shard since?"""
        ready = self.ready
        return bool(ready and ready["text"] and ready["offered"] and not ready["told"] and self.shard_at < ready["offered"]
                    and time.monotonic() - ready["offered"] < seconds and self._wanted())

    def offers(self):
        """May the shard key be the answer to his offer?"""
        return self._open(ASK_S)

    def asked(self, question):
        """Does V want to hear them now? If in doubt the language model gets them together with the question, see context()."""
        ready = self.ready
        if not ready or not ready["text"] or ready["told"] or not self.archie.progression.hears_johnny or len(question.split()) > 14:
            return False
        return bool(ASKS.search(question) or self._open(ASK_S) and TELLS.search(question) or self._open(JUST_S) and YES.search(question))

    def tell(self, question=None):
        ready = self.ready
        ready["told"] = True
        self._say(ready["text"], self.archie.generation, (ready["talk"], None, 0), ready["grave"],
                  question or "Tell me your thoughts on my conversation with Mr. Linder.")

    def _compose(self, talk, generation, grave, extra="", before=(), visitor=False, offered=False):
        """extra: more rules. before: what he is going to say first. visitor: see with_visitor(). offered: thoughts V has to ask for,
        then "" is an answer as well: only banter."""
        from persona import JOHNNY_FORM, event_prompt, johnny_examples
        archie = self.archie
        if not archie.budget.allows_remark():
            return None
        system = event_prompt(archie.game.context_block() + HEARS_NOTE + archie.progression.manner_note(), list(self.earlier),
                              (JOHNNY_OFFERED_RULES if offered else JOHNNY_RULES) + ((JOHNNY_GRAVE if visitor else self._gravity(talk)) if grave else "") + extra
                              + johnny_examples(grave, visitor, offered) + (JOHNNY_BEFORE.format("\n".join(before)) if before else ""))
        german = archie.german
        system = german.note(system + ((JOHNNY_OFFERED_GERMAN if offered else JOHNNY_GERMAN) if german.on else ""))
        form_asked = JOHNNY_OFFERED_FORM if offered else JOHNNY_FORM
        asked = f"THE CONVERSATION YOU JUST HEARD:\n{talk}\n"
        request, second_best, fewest, begun = asked + form_asked, None, 99, time.monotonic()
        for draft in range(DRAFTS):
            if draft and time.monotonic() - begun > DRAFTING_S:
                break
            try:
                answer = "".join(archie._race(system, [], request, generation, True, LIMIT_S, MAX_TOKENS,
                                              thinking=THINKING, patience=PATIENCE_S))
            except Exception as error:  # noqa: BLE001 - then he keeps it short
                logging.info("Johnny | no answer from the language model: %s", error)
                break
            if offered and LIGHT.search(answer):
                logging.info("Johnny | only banter, he keeps it to himself")
                return ""
            form = (OFFERED_FORM if offered else FORM).search(answer)
            line, text = (form["line"], form["text"]) if form else ("", re.sub(r"(?im)^\W*((WEIGHT|LINE|WORDS)\W*:.*|THOUGHTS\W*:)", "", answer))
            words, text = german.split(form["words"] or "") if form and not offered else "", german.split(text)
            if german.on:
                line = re.sub(r"\s*\{[^{}]*\}", "", line)
            text = clean_for_speech(aloud(words, text) if form and not offered else text)
            if german.on and words:
                quote_in_german(german, words, text)
            size = len(text.split())
            problem = ("you cannot know what is to come" if FORETELLS.search(text)
                       else "never claim that the operator did not answer" if SILENT.search(text)
                       else "nobody spoke of that" if any(word.search(text) and not word.search(talk) for word in UNSAID)
                       else "too long" if size > MAX_WORDS else "nothing said" if size < 4
                       else "these are the words of an example" if self._borrowed(text) else None)
            if not problem:
                problems = list(flaws(text, line, talk, " ".join(before), visitor))
                if offered and RETELLS.search(text):
                    problems.insert(0, "do not begin with what the operator said. Begin with the subject, so that it is clear what you are speaking of")
                if offered and not re.search(r"\bLinder\b", text):
                    problems.append("Mr. Linder is missing. Some time has passed, so name him")
                if form and not offered and form["words"] is None:
                    problems.append("the part WORDS is missing")
                if not problems:
                    logging.info("Johnny | what stayed with him: %s", line or "-")
                    return text
                if len(problems) < fewest:
                    second_best, fewest = text, len(problems)
                problem = ". Also: ".join(problems[:3])
            logging.info("Johnny | thoughts rejected, %s: %s", problem, text)
            request = (f'{asked}\nYour last draft was: "{text}"\nIt will not do: {problem}. Write a new one in '
                       f"{'45 to 75' if visitor else '30 to 60' if grave else '40 to 75'} words, and do not keep its wording.\n{form_asked}")
        return second_best

    @staticmethod
    def _borrowed(text):
        from persona import JOHNNY_EXAMPLES, JOHNNY_OFFERED_EXAMPLES, JOHNNY_LIGHT_EXAMPLE, JOHNNY_VISITOR_EXAMPLE
        known = " ".join(right for _, _, right in (*JOHNNY_EXAMPLES, *JOHNNY_OFFERED_EXAMPLES, JOHNNY_LIGHT_EXAMPLE, JOHNNY_VISITOR_EXAMPLE))
        return any(len(sentence.split()) > 4 and sentence in known for sentence in re.split(r"(?<=[.!?])\s+", text))

    @staticmethod
    def _sentences(text):
        from text_tools import SentenceStream
        splitter = SentenceStream()
        return [*splitter.feed(text + " "), *splitter.flush()]

    def _say(self, text, generation, due, grave, question=None):
        """question: V asked for it"""
        archie = self.archie
        parts = [self._sentences(part) for part in (text if isinstance(text, tuple) else (text,))]  # a tuple: he speaks of two conversations
        text = " ".join(text) if isinstance(text, tuple) else text
        opening = INTERFACE_LINES[due[1]] if due[1] else ()
        said = " ".join([line for line in opening if isinstance(line, str)] + [text])
        logging.info("A.R.C.H.I.E. (thoughts on Johnny) | %s", said)
        archie.cancel.clear()
        archie.reactor.spoke()
        archie.history.append(("user", question or "[You overheard a conversation between the operator and Mr. Linder and gave your thoughts on it.]"))
        archie.history.append(("model", said))
        self.earlier.append(text)
        archie.aside = (generation, "johnny")
        now = time.monotonic()
        memory = None if question else self._memory(due)
        if memory:
            lines = [line for line in memory[1] if isinstance(line, str)]
            self.joined = archie.tells(memory[0], generation, lines)
            logging.info("A.R.C.H.I.E. (memory %s, right after it) | %s", memory[0], " ".join(lines))
        with self.lock:
            if opening:
                self.opening = (due, generation, now + OPENING_S)
            if grave and not question:
                self.rest_until = now + (OPENING_S if opening else 0) + (MEMORY_S if memory else 0) + (TWICE_S if len(parts) > 1 else 0) + GRAVE_REST_S
        if opening:
            archie.reactor.drop("job_done")  # "That concluded the assignment, Sir." has no place after this
        for line in opening:
            archie.sentences.put((generation, line, time.perf_counter()))
        for place, sentences in enumerate(parts):
            if place:
                archie.sentences.put((generation, PART_PAUSE_S, time.perf_counter()))
            for number, sentence in enumerate(sentences):
                if number:
                    archie.sentences.put((generation, SENTENCE_PAUSE_S, time.perf_counter()))
                archie.sentences.put((generation, sentence, time.perf_counter()))
        if memory:
            archie.sentences.put((generation, MEMORY_PAUSE_S, time.perf_counter()))
            for line in memory[1]:
                archie.sentences.put((generation, line, time.perf_counter(), self.joined))

    def context(self, question):
        if not self.archie.progression.hears_johnny or not (self._open(ASK_S) or ABOUT.search(question)):
            return ""
        offer = ("\nYou have offered the operator your thoughts on it, and they have not heard them yet. Only if they ask for them now, say these, "
                 f"word for word, however many sentences they are:\n{self.ready['text']}") if self._open(ASK_S) else ""
        return HEARS_NOTE + offer + (f"\nThe last conversation between him and V that you heard:\n{self.last}" if self.last else "")
