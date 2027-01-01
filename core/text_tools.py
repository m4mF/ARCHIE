"""Sentence splitting for speaking while the reply is still streaming."""

import re
import unicodedata

# A sentence ends at . ! ? or … followed by space/end, but not after common abbreviations.
_ABBREV = {"mr", "mrs", "ms", "dr", "st", "vs", "etc", "e.g", "i.e", "z.b", "bzw", "nr"}
_END = re.compile(r"([.!?\u2026]+)([\"')\]]*)(\s+|$)")


class SentenceStream:
    """Feed text pieces, get complete sentences back as soon as they are done."""

    def __init__(self, min_chars=12):
        self.buffer = ""
        self.min_chars = min_chars

    def feed(self, piece):
        self.buffer += piece
        out = []
        start = 0
        for match in _END.finditer(self.buffer):
            if not match.group(3):  # end of buffer: wait, more text may follow
                continue
            candidate = self.buffer[start:match.end()].strip()
            last_word = re.findall(r"[\w.]+$", self.buffer[start:match.start()])
            if last_word and last_word[0].lower().rstrip(".") in _ABBREV:
                continue
            if len(candidate) < self.min_chars:
                continue
            out.append(candidate)
            start = match.end()
        self.buffer = self.buffer[start:]
        return out

    def flush(self):
        rest = self.buffer.strip()
        self.buffer = ""
        return [rest] if rest else []


_ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen "
         "nineteen").split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()


def _below_thousand(number):
    words = [f"{_ONES[number // 100]} hundred"] if number >= 100 else []
    rest = number % 100
    if rest:
        words.append(_ONES[rest] if rest < 20 else _TENS[rest // 10 - 2] + (f"-{_ONES[rest % 10]}" if rest % 10 else ""))
    return " and ".join(words)


def spell_thousands(text):
    """11,206 in words, so that the voice does not stumble over the comma."""
    def words(match):
        thousands, rest = int(match[1]), int(match[2])
        joint = " " if rest >= 100 else " and "
        return f"{_below_thousand(thousands)} thousand" + (joint + _below_thousand(rest) if rest else "")
    return re.sub(r"(?<![\d,.])([1-9]\d{0,2}),(\d{3})(?![\d]|,\d)", words, text)


def plain_text(text):
    """Game text without markup such as <Rich color="...">, and with real line breaks: the game
    writes them as a backslash and an n, which the voice would read out."""
    return re.sub(r"</?[A-Za-z][^<>]*>", " ", re.sub(r"(?:\\r)?\\n", "\n", text))


# --- reading shards aloud -------------------------------------------------
# Seconds of silence, on top of the 0.35 s that trim_silence() in effects.py leaves between two pieces.
TITLE_PAUSE_S, LINE_PAUSE_S, NAME_PAUSE_S, EMOTICON_PAUSE_S = 0.8, 0.65, 0.35, 0.1

_SPEAKER = re.compile(r"([^:]{1,45}):(?=\s|$)\s*")
_SMALL_WORDS = {"a", "and", "da", "de", "del", "der", "la", "of", "the", "van", "von"}

# What the voice says for an emoticon. The longer pattern comes first where two could match.
_EMOTICONS = [(re.compile(pattern), words) for pattern, words in (
    (r">[:=]-?[(\[]+", "Angry face."),
    (r"[:=]'-?\(+", "Crying face."),
    (r"[:=]'-?\)+", "Tears of joy."),
    (r"[xX]-?D+|xd+", "Laughing."),
    (r";-?[)D\]]+", "Wink."),
    (r"[:=]-?D+", "Big grin."),
    (r"[:=]-?[)\]]+", "Smile."),
    (r"[:=]-?[(\[]+", "Sad face."),
    (r"[:=]-?[pP]+", "Tongue out."),
    (r"[:=]-?[oO0]+|[oO]_+[oO]", "Surprised face."),
    (r"[:=]-?[/\\|]+|-_+-", "Unimpressed face."),
    (r"[:=]-?\*+", "Kiss."),
    (r"\^_*\^", "Happy face."),
    (r"</3+", "Broken heart."),
    (r"<3+", "Heart."),
)]
_EMOTICON = re.compile(
    # On its own or right after a sentence mark; ":D" also directly behind a word ("choom:D").
    r"(?:(?<![^\s.!?,\u2026])(?:" + "|".join(pattern.pattern for pattern, _ in _EMOTICONS) + r")|(?<=[a-z]):-?D+)(?![^\s.!?,\u2026])"
    r"|[\U0001F300-\U0001FAFF\u2600-\u27BF][\uFE0F\u200D\U0001F3FB-\U0001F3FF]*")


class ReadAloud(str):
    """A piece of a shard: the voice's own silence around it is cut, so that the pauses are exact."""


def _emoticon_words(found):
    for pattern, words in _EMOTICONS:
        if pattern.fullmatch(found):
            return words
    return unicodedata.name(found[0], "").capitalize() + "."


def _split_speaker(line):
    """("Lori Banko", "Got it.") for "LORI BANKO: Got it.", or (None, line) if no name leads the line."""
    match = _SPEAKER.match(line)
    if not match:
        return None, line
    name = " ".join(re.sub(r"[\[\]<>*]", " ", match.group(1)).split())
    words = name.split()
    if not 1 <= len(words) <= 5 or not re.search(r"\w", name) or re.search(r"[!?,;]", name):
        return None, line
    if len(words) > 1 and not all(re.match(r"[A-Z\d\u00c0-\u00de#@&(\"']", word) or word in _SMALL_WORDS for word in words):
        return None, line  # half a sentence such as "All you gotta do is:"
    # The game writes names in capitals, which the voice may spell out. Short forms (NCPD) stay.
    name = " ".join("Dr." if word == "DR" else word.title() if len(word) > 2 and word.isupper() and re.search(r"[AEIOUY]", word) else word
                    for word in words)
    return name, line[match.end():]


def reading_lines(title, text):
    """A shard for reading aloud: pieces of text and, as float, pauses in seconds between them.
    In a chat the name stands apart from what is said, and emoticons are named instead of spelled."""
    out = []
    for line in plain_text(text).splitlines():
        speaker, said = _split_speaker(line.strip())
        pieces, start = [], 0
        for match in _EMOTICON.finditer(said):
            pieces += reading_chunks(said[start:match.start()])
            pieces += [EMOTICON_PAUSE_S] * bool(pieces) + [_emoticon_words(match.group())]
            start = match.end()
        rest = reading_chunks(said[start:])
        pieces += [EMOTICON_PAUSE_S] * bool(start and rest) + rest
        if speaker:
            if out:
                out.append(LINE_PAUSE_S)
            out.append(speaker + ".")
            if pieces:
                out.append(NAME_PAUSE_S)
        out += pieces
    if not out:
        return []
    return [ReadAloud(piece) if isinstance(piece, str) else piece
            for piece in reading_chunks(title + ".") + [TITLE_PAUSE_S] + out]


def reading_chunks(text, limit=280):
    """Game text word for word, cut at sentence and line ends into pieces the voice can handle."""
    chunks = []
    for line in plain_text(text).splitlines():
        line = " ".join("".join(c if c.isprintable() else " " for c in line).split())
        if not re.search(r"\w", line):
            continue  # separators like ----
        splitter = SentenceStream()
        for sentence in splitter.feed(line) + splitter.flush():
            while len(sentence) > limit:
                cut = max(sentence.rfind(mark, 40, limit) for mark in (", ", "; ", ": "))
                cut = cut + 1 if cut > 0 else sentence.rfind(" ", 1, limit)
                cut = cut if cut > 0 else limit
                chunks.append(sentence[:cut].strip())
                sentence = sentence[cut:].strip()
            if re.search(r"\w", sentence):
                chunks.append(sentence)
    return chunks


def first_sentence(text):
    """Only the first sentence. The dots in "Mr. Linder" and "A.R.C.H.I.E. is" do not end one."""
    return re.split(r"(?<=[.!?])(?<!\b[A-Z]\.)(?<!\b(?:Mr|Ms|Dr|St)\.)\s+", text.strip(), maxsplit=1)[0]


def clean_for_speech(text):
    """Remove markdown and stage directions an LLM may add."""
    text = re.sub(r"[*_`#>]", "", text)
    text = re.sub(r"\([^)]*\b(?:sigh|pause|laugh)s?\b[^)]*\)", "", text, flags=re.I)
    return " ".join(text.split())


def sounds_alike(one, other):
    """True if two remarks share at least two telling words and half of the shorter one's."""
    first, second = ({word for word in re.findall(r"[a-z]+", text.lower()) if len(word) > 3} - {"your", "that", "this", "with"}
                     for text in (one, other))
    shared = len(first & second)
    return shared >= 2 and shared * 2 >= min(len(first), len(second))


# "Another trip to the Afterlife. I trust it has improved since our last visit": he has never been there.
_SHARED_PAST = re.compile(
    r"\b(last|previous|earlier|first) (visit|trip|stay|time|encounter|meeting)\b|\bsince (we|you) (last|were)\b"
    r"|\banother (trip|visit|evening|night|round) (to|at|in)\b|\b(we|you)( are|'re) back\b|\bback (at|in|to) (the|this|that)\b"
    r"|\b(return(s|ed|ing)? to|revisit\w*|once (more|again)|as (usual|always)|the usual|old haunts?|familiar (haunts?|ground|territory))\b"
    r"|\b(we|you)( have|'ve) (been|seen|met)\b", re.I)


PLACES = re.compile(r"\b(?:districts?|neighbou?rhoods?|Night City|Watson|Kabuki|Little China|Northside|Arasaka Waterfront|Westbrook|Japantown"
                    r"|Charter Hill|North Oaks?|City Cent(?:er|re)|Downtown|Corpo Plaza|Heywood|(?:The )?Glen|Wellsprings|Vista del Rey"
                    r"|Santo Domingo|Arroyo|Rancho Coronado|Pacifica|Coastview|West Wind Estate|Dogtown|Badlands|Morro Rock)\b", re.I)
VEHICLES = re.compile(r"\b(?:vehicles?|cars?|trucks?|vans?|(?:motor)?bikes?|motorcycles?|engines?|upholstery|leather|seats?|suspension|bodywork|paintwork"
                      r"|dashboard|windscreen|tyres?|tires?|chassis|horsepower)\b", re.I)


def off_topic(text, names=(), driving=False):
    """Does the remark after a report wander off to the district or, if V was on foot, to a car (m4mF, 2026-12-31)?
    names: what the game calls the place and the vehicle at the moment."""
    words = "|".join(re.escape(name) for name in names if len(name) > 2)
    return bool(PLACES.search(text) or not driving and VEHICLES.search(text)
                or words and re.search(rf"\b(?:{words})\b", text, re.I))


def claims_shared_past(text, known):
    """True if a remark speaks of earlier visits or meetings and what it was made from says nothing of the kind."""
    return bool(_SHARED_PAST.search(text)) and not re.search(r"\b(return\w*|back|again|last|revisit\w*)\b", known, re.I)


# --- what the speech recognition hears -----------------------------------
# It does not know these names and writes what they sound like.
_ARCHIE = re.compile(r"^(a(r|t)?(ch|sh|sch|ssh|tch|tsch)(ie|i|y)|\u0430(\u0440)?(\u0445|\u0448|\u0447)\u0438)\b", re.I)
_SHARD = re.compile(r"\b(?:chart|shart|shad|schad|schart|schard)(s?)\b", re.I)
_GERMAN = re.compile(r"[\u00e4\u00f6\u00fc\u00df]|\b(ich|du|mir|mich|dir|dich|der|das|den|dem|ein|eine|einen|ist|bin|bist|sind"
                     r"|und|oder|nicht|kein|keine|wie|wer|wo|warum|wann|welche\w*|mein\w*|dein\w*|mit|von|auf|f\u00fcr"
                     r"|hab|habe|hast|kannst|soll|lies|ja|nein|danke|bitte|jetzt|noch|mal|das|es|er|sie|zu|im|des|sich|auch|wird|hat|aus|bei|nach|als)\b", re.I)


def fix_names(text):
    return _SHARD.sub(r"Shard\1", _ARCHIE.sub("Archie", text))


def sounds_german(text):
    return bool(_GERMAN.search(text))
