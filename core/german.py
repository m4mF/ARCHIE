"""German subtitles. He speaks English; if the game's subtitles are set to German, what he says is shown in German.

Three sources, none of which costs a request of its own:
- lore/subtitles_de.json: everything he says word for word, translated by hand. {word}, {a} and {m} are filled in while he speaks
- the figures after a fight are put together in persona.fight_report(), so their German is put together here as well
- the language model writes the German right behind each English sentence, in the same answer: Quite so, Sir. {Ganz recht, Sir.}
Without a translation the English words are shown. With any other language of the subtitles nothing here does anything.
"""

from collections import OrderedDict
import json
import logging
import re
import threading
import time

from text_tools import SentenceStream, clean_for_speech

KEEP = 300        # translated sentences of the language model
WAIT_S = 1.5      # for the German of a sentence whose sound already plays
MAX_TOKENS = 320  # both languages together
CHAT_WORDS = {"sky": "Himmel", "smog": "Smog"}  # what V called the thing above the city, see progression.py

NOTE = """

SUBTITLES: You speak English, and the operator reads along in German. So behind every sentence you write the same sentence in German in
curly brackets, before the next English one begins. This goes for every answer and every form asked for here. For example:
Quite so, Sir. {Ganz recht, Sir.} I shall pretend I did not hear that. {Ich werde so tun, als hätte ich das nicht gehört.}
- All rules on language, length and number of words count for the English alone. The German adds nothing and leaves nothing out.
- Write German as such a man would speak it, not word for word: natural, dry, well-mannered. The wit has to work in German.
- Plain, idiomatic German beats a literal rendering: "Mir geht es bestens, Sir", not "Die Betriebsparameter sind optimal, Sir". But the
  meaning must stay: disappointment is "Enttäuschung", and what "leaves much to be desired" "lässt sehr zu wünschen übrig".
- You address the operator as "Sie" and "Sir". "Mr. Linder" stays "Mr. Linder".
- Names of people, places, jobs and songs stay as they are. Job is "Auftrag", shard "Splitter", ripperdoc "Ripperdoc", quickhack
  "Quickhack", RAM "Speicher", engram "Engramm", construct "Konstrukt".
- Curly brackets are for this alone. If you stay silent, write only SILENCE."""

_DOWN = {"down": "außer Gefecht", "out of action": "ausgeschaltet", "dealt with": "erledigt", "neutralised": "neutralisiert"}
_CLASHES = {"One": "Ein", "Two": "Zwei", "Three": "Drei", "Four": "Vier", "Five": "Fünf"}


def _time(words, dative=False):
    """spoken_duration() in German. dative: after "in" and "nach"."""
    one = "einer" if dative else "eine"
    out = []
    for part in words.split(" and "):
        number, unit = part.split(" ")
        name = "Minute" if unit.startswith("minute") else "Sekunde"
        out.append(f"{one} {name}" if number in ("one", "1") else f"{number} {name}n")
    return " und ".join(out)


def _asleep(words):
    if not words:
        return ""
    who = re.match(r", (\w+) of them", words)
    some = "" if not who else "alle " if who[1] == "all" else f"{who[1]} davon "
    return f", {some}lediglich bewusstlos"


_COUNT = r"(\d+) (?:hostile|opponent)s?"
_ASLEEP = r"(, merely unconscious|, \w+ of them merely unconscious)?"
_TOOK = r"((?:one|\d+) (?:minute|second)s?(?: and \d+ seconds?)?)"
_DONE = "(" + "|".join(_DOWN) + ")"
# The sentences of persona.fight_report() with figures in them
_FIGURES = [(re.compile(pattern), words) for pattern, words in (
    (rf"{_COUNT} {_DONE}{_ASLEEP}\.", lambda m: f"{m[1]} Gegner {_DOWN[m[2]]}{_asleep(m[3])}."),
    (rf"{_COUNT} {_DONE} in {_TOOK}{_ASLEEP}\.", lambda m: f"{m[1]} Gegner in {_time(m[3], True)} {_DOWN[m[2]]}{_asleep(m[4])}."),
    (r"(\d+) vehicles? destroyed\.", lambda m: f"{m[1]} Fahrzeug{'e' * (m[1] != '1')} zerstört."),
    (rf"(\w+) clash(?:es)?, {_TOOK} in all\.",
     lambda m: f"{_CLASHES.get(m[1], m[1])} {'Zusammenstoß' if m[1] == 'One' else 'Zusammenstöße'}, insgesamt {_time(m[2])}."),
    (rf"Duration, {_TOOK}\.", lambda m: f"Dauer: {_time(m[1])}."),
    (rf"It took {_TOOK}\.", lambda m: f"Es dauerte {_time(m[1])}."),
    (rf"Over in {_TOOK}\.", lambda m: f"Vorbei nach {_time(m[1], True)}."),
    (rf"Time taken, {_TOOK}\.", lambda m: f"Benötigte Zeit: {_time(m[1])}."),
    (rf"Finished after {_TOOK}\.", lambda m: f"Beendet nach {_time(m[1], True)}."),
    (r"Lowest health, (\d+) percent\.", lambda m: f"Niedrigster Gesundheitswert: {m[1]} Prozent."),
    (r"Your health dropped to (\d+) percent at the lowest point\.", lambda m: f"Ihre Gesundheit fiel zwischenzeitlich auf {m[1]} Prozent."),
    (r"At worst, you were down to (\d+) percent health\.", lambda m: f"Im schlimmsten Moment waren Sie bei {m[1]} Prozent Gesundheit."),
    (r"Your health bottomed out at (\d+) percent\.", lambda m: f"Der Tiefpunkt Ihrer Gesundheit lag bei {m[1]} Prozent."),
    (r"Total damage taken, (\d+) percent of your health\.", lambda m: f"Erlittener Schaden insgesamt: {m[1]} Prozent Ihrer Gesundheit."),
    (r"Healing included, you lost (\d+) percent of your health in all\.",
     lambda m: f"Die Heilung eingerechnet, haben Sie insgesamt {m[1]} Prozent Ihrer Gesundheit verloren."),
    (r"Added up, the damage to you comes to (\d+) percent of your health\.",
     lambda m: f"Zusammengerechnet beläuft sich Ihr Schaden auf {m[1]} Prozent Ihrer Gesundheit."),
    (r"Currently at (\d+) percent\.", lambda m: f"Derzeit bei {m[1]} Prozent."),
    (r"You are now at (\d+) percent\.", lambda m: f"Sie sind jetzt bei {m[1]} Prozent."),
    (r"At present, (\d+) percent\.", lambda m: f"Im Augenblick {m[1]} Prozent."),
)]
# And those without
REPORT = {
    "You are entirely unharmed.": "Sie sind völlig unversehrt.",
    "Not a scratch on you.": "Sie haben nicht einen Kratzer.",
    "You came away unscathed.": "Sie sind unbeschadet davongekommen.",
    "You took no damage yourself.": "Sie selbst haben keinen Schaden genommen.",
    "Your health never left one hundred percent.": "Ihre Gesundheit blieb durchweg bei hundert Prozent.",
    "You came through without a single injury.": "Sie haben es ohne eine einzige Verletzung überstanden.",
    "Your own health is untouched.": "Ihre eigene Gesundheit ist unangetastet.",
    "Not so much as a bruise on you.": "Sie haben nicht einmal einen blauen Fleck.",
    "You are still at full health.": "Sie sind weiterhin bei voller Gesundheit.",
    "You did not lose a drop of blood.": "Sie haben keinen Tropfen Blut verloren.",
    "There is nothing on you to patch up.": "An Ihnen gibt es nichts zu flicken.",
    "You finished exactly as healthy as you started.": "Sie sind genauso gesund herausgekommen, wie Sie hineingegangen sind.",
    "Barely a scratch on you.": "Sie haben kaum einen Kratzer.",
    "You were grazed, nothing more.": "Es hat Sie gestreift, mehr nicht.",
    "The damage to you is negligible.": "Ihr Schaden ist nicht der Rede wert.",
    "Fully recovered.": "Vollständig erholt.",
    "You are back to full health.": "Sie sind wieder bei voller Gesundheit.",
    "All of it healed by now.": "Alles inzwischen verheilt.",
    "You have since recovered completely.": "Sie haben sich seitdem vollständig erholt.",
    "Quiet work, Sir.": "Leise Arbeit, Sir.",
    "Discreetly done, Sir.": "Diskret erledigt, Sir.",
    "Stealth report, Sir.": "Schleichbericht, Sir.",
    "Nobody heard a thing, Sir.": "Niemand hat etwas gehört, Sir.",
    "Silently handled, Sir.": "Lautlos geregelt, Sir.",
    "Most discreet, Sir.": "Überaus diskret, Sir.",
    "Race report, Sir.": "Rennbericht, Sir.",
    "Race incident report, Sir.": "Bericht über die Zwischenfälle im Rennen, Sir.",
    "Trackside summary, Sir.": "Zusammenfassung vom Streckenrand, Sir.",
    "Vehicle combat report, Sir.": "Fahrzeugkampfbericht, Sir.",
    "Road hostilities concluded, Sir.": "Kampfhandlungen auf der Straße beendet, Sir.",
    "Roadside summary, Sir.": "Zusammenfassung vom Straßenrand, Sir.",
    "The road is quiet again, Sir.": "Auf der Straße ist wieder Ruhe, Sir.",
    "Combat report, Sir.": "Kampfbericht, Sir.",
    "Engagement over, Sir.": "Gefecht vorbei, Sir.",
    "Fight concluded, Sir.": "Kampf beendet, Sir.",
    "Hostilities concluded, Sir.": "Feindseligkeiten beendet, Sir.",
    "All quiet again, Sir.": "Alles wieder ruhig, Sir.",
    "That settles it, Sir.": "Damit wäre das geklärt, Sir.",
}


def _key(text):
    return clean_for_speech(text)


def _sentences(text):
    splitter = SentenceStream()
    return splitter.feed(text + " ") + splitter.flush()


def _aligned(text, count):
    """A German text in as many pieces as there are English sentences."""
    found = _sentences(text)
    if len(found) == count:
        return found
    from subtitles import parts
    found = parts(text, count=count)
    return found if len(found) == count else None


class German:
    def __init__(self, path=None):
        self.on = self.reported = False
        self.lines, self.patterns = {}, []
        self.answers = OrderedDict()  # what the language model said
        self.awaited = set()          # its sentences whose German is still being written
        self.news = threading.Condition()
        if path:
            try:
                self._load(json.loads(path.read_text(encoding="utf-8-sig")))
            except (OSError, ValueError) as error:
                logging.warning("Subtitles | no German for his fixed lines: %s", error)

    def _load(self, lines):
        for english, german in {**lines, **REPORT}.items():
            if "{" in english:
                pattern = re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>.+?)", re.escape(english))
                self.patterns.append((re.compile(pattern), german))
                continue
            self.lines[_key(english)] = german
        for english, german in lines.items():  # he may say a longer one sentence by sentence
            said = _sentences(english)
            if "{" not in english and len(said) > 1:
                for one, other in zip(said, _aligned(german, len(said)) or ()):
                    self.lines.setdefault(_key(one), other)

    def language(self, name):
        """name: the game's setting for the subtitles, such as "en-us" or "de-de" """
        on, self.reported = str(name).lower().startswith("de"), True
        if on != self.on:
            self.on = on
            logging.info("Subtitles | %s", "in German, as in the game's settings" if on else "in English")

    # --- looking it up ----------------------------------------------------
    def _known(self, text):
        with self.news:
            found = self.answers.get(text) or self.lines.get(text)
        if found:
            return found
        for pattern, german in self.patterns:
            match = pattern.fullmatch(text)
            if match:
                return german.format(**{name: CHAT_WORDS.get(value.lower(), value) for name, value in match.groupdict().items()})
        for pattern, words in _FIGURES:
            match = pattern.fullmatch(text)
            if match:
                return words(match)
        return None

    def find(self, text):
        """The German for something he says, or None."""
        text = _key(text)
        found = self._known(text)
        if found or not text:
            return found
        out = []
        while text:  # several sentences in one piece
            ends = [match.end() for match in re.finditer(r"[.!?\u2026][\"')\]]*(?=\s|$)", text)]
            for end in reversed(ends):
                found = self._known(text[:end])
                if found:
                    out.append(found)
                    text = text[end:].strip()
                    break
            else:
                return None
        return " ".join(out)

    def subtitle(self, text, wait=False):
        """What the subtitle shows. wait: his voice has begun, so now it is needed. None: not known yet."""
        if not self.on:
            return text
        key, until = _key(text), time.monotonic() + WAIT_S
        with self.news:
            while key in self.awaited:
                left = until - time.monotonic()
                if not wait:
                    return None
                if left <= 0:
                    break
                self.news.wait(left)
        return self.find(text) or text

    # --- from the language model -------------------------------------------
    def remember(self, english, german):
        """A pair as a whole and sentence by sentence, because that is how he says it."""
        english, german = _key(english), _key(german)
        if not english or not german:
            return
        said = _sentences(english)
        pairs = [(english, german)] + (list(zip(said, _aligned(german, len(said)) or ())) if len(said) > 1 else [])
        with self.news:
            for one, other in pairs:
                self.answers[_key(one)] = other
                self.answers.move_to_end(_key(one))
            while len(self.answers) > KEEP:
                self.answers.popitem(last=False)
            self.awaited.difference_update(map(_key, [english, *said]))
            self.news.notify_all()

    def expect(self, sentence):
        with self.news:
            self.awaited.add(_key(sentence))

    def give_up(self, sentences):
        with self.news:
            self.awaited.difference_update(map(_key, sentences))
            self.news.notify_all()

    def note(self, system):
        return system + NOTE if self.on else system

    @property
    def max_tokens(self):
        """None: as usual."""
        return MAX_TOKENS if self.on else None

    def history(self, history):
        """What he said before, in the form in which he is to go on."""
        if not self.on:
            return list(history)
        out = []
        for role, text in history:
            if role == "model":
                pairs = [(one, self.find(one)) for one in _sentences(text)]
                if not all(german for _, german in pairs):
                    pairs = [(text, self.find(text))]
                if all(german for _, german in pairs):
                    text = " ".join(f"{one} {{{german}}}" for one, german in pairs)
            out.append((role, text))
        return out

    def stream(self):
        """For an answer that is still being written."""
        return Bilingual(self) if self.on else SentenceStream()

    def split(self, answer):
        """The English of a finished answer. Its German is remembered."""
        if not self.on or "{" not in answer:
            return answer
        stream = Bilingual(self)
        stream.feed(answer)
        stream.flush()
        return stream.english


class Bilingual:
    """Like SentenceStream, but keeps back what stands in curly brackets: the German of the sentences before it."""

    def __init__(self, german):
        self.german = german
        self.splitter = SentenceStream()
        self.inside = None     # the German being written, None = outside
        self.block, self.said = "", []  # the English since the last German, and its sentences already handed out
        self.whole = []

    @property
    def english(self):
        """Everything so far, as one text."""
        return re.sub(r" +(?=\n|$)", "", re.sub(r" {2,}", " ", "".join(self.whole))).strip()

    def _out(self, sentences):
        for sentence in sentences:
            self.said.append(sentence)
            self.german.expect(sentence)
        return sentences

    def feed(self, piece):
        out = []
        for part in re.split(r"([{}])", piece):
            if part == "{" and self.inside is None:
                out += self._out(self.splitter.flush())  # nothing more belongs to it: he can say it at once
                self.inside = ""
            elif part == "}" and self.inside is not None:
                self._pair()
            elif self.inside is not None:
                self.inside += part
            elif part not in ("{", "}"):
                self.block += part
                self.whole.append(part)
                out += self._out(self.splitter.feed(part))
        return out

    def _pair(self):
        english, german, self.inside = self.block, self.inside, None
        if len(self.said) == 1:
            english = self.said[0]
        self.german.remember(english, german)
        self.german.give_up(self.said)
        self.block, self.said = "", []

    def flush(self):
        """The answer is over, or was cut off."""
        out = self._out(self.splitter.flush()) if self.inside is None else []
        if self.inside and re.search(r"[.!?\u2026][\"'\u201c\u201d]*\s*$", self.inside):
            self._pair()  # only the last bracket is missing
        self.inside = None
        self.close()
        return out

    def close(self):
        """No more German will come."""
        self.german.give_up(self.said)
        self.said = []
