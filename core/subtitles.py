"""What A.R.C.H.I.E. says, as a subtitle in the game, in time with the sound.

The game mod (from version 27 on) lays an empty subtitle.json next to the event file and shows whatever
stands in it with the game's own subtitles, so only if those are switched on. Without that file nothing is
written. The words appear when their sound is played, not when it is made.
"""

import json
import logging
import queue
import threading
import time

import numpy as np

from text_tools import ReadAloud, plain_text

FILE = "subtitle.json"
BEAT_S = 1       # written again this often: the mod takes a subtitle away once nobody renews it
LINE = 130       # characters; longer sentences follow in parts
TOLD = object()  # not a subtitle, see told()
AUDIBLE = 0.03   # of the loudest sample: the silence around the voice shows no words


class _Cue:
    """Looks like a threading.Event to the player, which may set it several times."""

    def __init__(self, fire):
        self.fire, self.done = fire, False

    def set(self):
        if not self.done:
            self.done = True
            self.fire()

    def again(self):
        """The clip is played once more from the start."""
        self.done = False


def parts(text, longest=LINE, count=None):
    """A long sentence in pieces of about the same length, cut after a comma if one is near. count: in so many, however long."""
    text = " ".join(plain_text(text).split())
    count = count or -(-len(text) // longest)
    found, start = [], 0
    for number in range(1, count):
        goal = len(text) * number // count
        spaces = [at for at in range(start + 1, len(text)) if text[at] == " "]
        if not spaces:
            break
        cut = min(spaces, key=lambda at: abs(at - goal) - (25 if text[at - 1] in ",;:.!?" else 0))
        found.append(text[start:cut])
        start = cut + 1
    return found + [text[start:]] if text[start:] else found


class Late:
    """One of several pieces of a sentence whose translation is not there yet."""

    def __init__(self, german, text, number, count, piece):
        self.german, self.text, self.number, self.count, self.piece = german, text, number, count, piece

    def __len__(self):
        return len(self.piece)

    def words(self):
        found = parts(self.german.subtitle(self.text, wait=True), count=self.count)
        return found[self.number] if self.number < len(found) else found[-1]


class Subtitles:
    def __init__(self, event_files, latency=0.0, german=None):
        self.german = german    # if the game's subtitles are German, see german.py
        self.paths = [path.with_name(FILE) for path in event_files]
        self.latency = latency  # from the player's buffer to the ear
        self.cues = queue.Queue()
        self.generation = 0
        self.number = int(time.time())  # another one than before a restart
        self.beat = 0
        self.told_at = 0
        self.shown = None
        self.problem = None
        threading.Thread(target=self._run, name="Subtitles", daemon=True).start()

    def marks(self, text, clip):
        """For Player.enqueue: when the words of this clip appear and when they go."""
        size = np.abs(clip)
        loud = np.flatnonzero(size > AUDIBLE * size.max()) if len(clip) else ()
        shown = text if isinstance(text, ReadAloud) or not self.german else self.german.subtitle(text)
        pieces = parts(shown or text)
        if shown is None:  # the German is still being written: looked up when the words are heard
            pieces = [Late(self.german, text, number, len(pieces), piece) for number, piece in enumerate(pieces)]
        if not len(loud) or not pieces:
            return []
        begin, end = int(loud[0]), int(loud[-1]) + 1
        total, before, marks = sum(map(len, pieces)), 0, []
        for piece in pieces:
            marks.append((begin + (end - begin) * before // total, _Cue(lambda piece=piece: self._cue(piece))))
            before += len(piece)
        return marks + [(end, _Cue(lambda: self._cue(None)))]

    def clear(self):
        """He was cut off."""
        self.generation += 1
        self.cues.put((0, self.generation, None))

    def told(self):
        """The scene after "Automatic Love" is over for him: the mod may now complete the quest it held back, see voices.lua."""
        self.told_at = int(time.time())
        self.cues.put((0, self.generation, TOLD))

    def _cue(self, text):
        self.cues.put((time.monotonic() + self.latency, self.generation, text))

    def _run(self):
        while True:
            try:
                due, generation, text = self.cues.get(timeout=BEAT_S if self.shown else None)
            except queue.Empty:
                self._write()
                continue
            if text is TOLD:
                self._write()
                continue
            time.sleep(max(0, min(due - time.monotonic(), 1)))
            if isinstance(text, Late):
                text = text.words() if generation == self.generation else None
            if generation != self.generation or (text is None and self.shown is None):
                continue
            self.shown = text
            self.number += 1
            self._write()

    def _write(self):
        """In place: the game has the file open again and again, so it cannot be replaced. Half a line is no
        valid JSON, the mod then simply looks again."""
        self.beat += 1
        newest = None
        for path in self.paths:
            try:
                stamp = path.stat().st_mtime
            except OSError:
                continue
            if newest is None or stamp > newest[0]:
                newest = stamp, path
        if not newest:
            return
        line = json.dumps({"id": self.number, "beat": self.beat, "text": self.shown or "", "told_at": self.told_at}, ensure_ascii=False)
        try:
            with newest[1].open("r+b", buffering=0) as file:
                file.write(line.encode("utf-8"))
                file.truncate()
            problem = None
        except OSError as error:
            problem = str(error)
        if problem != self.problem:
            self.problem = problem
            if problem:
                logging.warning("Subtitles | cannot be passed to the game: %s", problem)
        elif self.beat == 1:
            logging.info("Subtitles | go to the game, which shows them if its subtitles are on")
