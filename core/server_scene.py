"""The side quest "Virtual Insanity": he asks for a look at a test recording on the servers next to Judy's workshop.

The game mod (server.lua) reports each step: "ask" when V comes past the servers, "gone" if V walks out, "look" when V
lets him, "rain" when V stands in the rain for the first time afterwards. The words are fixed (persona.SERVER_LINES).
While they are being said, his other remarks wait.
"""

import logging
import re
import threading
import time
import wave

import numpy as np

from persona import SERVER_LINES

WAIT_S = {"ask": 18, "rain": 45, "look": 120}  # for a moment in which nobody speaks; "look" only if he was cut off
SILENCE_S = 3.5  # after the recording he says nothing at first
ABOUT = re.compile(r"\b(rain|regen|regne|weather|wetter|recording|aufnahme|aufzeichnung|brain\s?dance|server|judy|lizz|"
                   r"feel|felt|gefühl|fühl)\w*", re.I)
NOTE = ("\n\nTHE TEST RECORDING, only if the operator asks about it: at Lizzie's Bar you asked to look at an anonymous test recording "
        "on the braindance servers next to Judy's workshop, and the operator let you. Eleven seconds of rain on somebody's "
        "skin, no name, no face. You receive V's senses only as readings, this was the sensation itself. It moved you, "
        "though you would put it more modestly. You looked at nothing else there and kept no copy, but you remember that you saw "
        "it. Do not claim that you had never felt anything before.")
WEATHER_NOTE = (" Long ago, at night in the laboratory, a voice used to tell you about the weather outside, which you had never seen. "
                "Now you know what that voice was talking about. You may say so.")


class ServerScene:
    def __init__(self, archie, rain_file):
        self.archie = archie
        self.lock = threading.Lock()
        self.due = None       # (step, until when)
        self.saying = None    # (step, generation)
        self.rain = self._load(rain_file)

    def _load(self, path):
        try:
            with wave.open(str(path), "rb") as file:
                if (file.getframerate(), file.getnchannels(), file.getsampwidth()) != (self.archie.voice.rate, 1, 2):
                    raise ValueError("another format")
                return np.frombuffer(file.readframes(file.getnframes()), "<i2").astype(np.float32) / 32768
        except (OSError, ValueError, EOFError, wave.Error) as error:
            logging.warning("Test recording | %s not used: %s", path.name, error)
            return None

    def busy(self):
        return bool(self.due or self.saying)

    def reset(self):
        """Another save is being loaded. What he is saying ends with it."""
        with self.lock:
            speaking = self.saying and self.saying[1] == self.archie.generation
            self.due = self.saying = None
        if speaking:
            self.archie.interrupt()

    def observe(self, step):
        archie = self.archie
        if step == "gone":
            with self.lock:
                if self.due and self.due[0] == "ask":
                    self.due = None
            return
        if step not in SERVER_LINES or not archie.progression.active or archie.player.volume <= 0:
            return
        logging.info("Virtual Insanity | %s", step)
        if step != "look":
            self.due = (step, time.monotonic() + WAIT_S[step])
            return
        archie.progression.recording_seen = True
        archie.interrupt()
        self._say(step, recording=True)

    def tick(self):
        archie = self.archie
        with self.lock:
            if self.saying:
                step, generation = self.saying
                if generation == archie.generation and archie.occupied():
                    return
                self.saying = None
                if generation == archie.generation:
                    archie.history.append(("user", "[You said this on your own.]"))
                    archie.history.append(("model", " ".join(text for text in SERVER_LINES[step] if isinstance(text, str))))
                    archie.reactor.spoke()
                elif step == "look":  # cut off by a question or a warning: his words belong to it
                    self.due = (step, time.monotonic() + WAIT_S[step])
            if not self.due:
                return
            step, until = self.due
            if time.monotonic() > until:
                logging.info("Virtual Insanity | no quiet moment for \"%s\"", step)
                self.due = None
                return
            if archie.occupied() or not archie.game.in_free_roam(at_home=True) or not archie.reactor.peaceful():
                return
            self.due = None
        self._say(step)

    def _say(self, step, recording=False):
        archie = self.archie
        archie.cancel.clear()
        archie.reactor.spoke()
        generation, lines = archie.generation, SERVER_LINES[step]
        if recording:
            if self.rain is not None:
                archie.player.enqueue(self.rain)
            lines = (SILENCE_S, *lines)
        logging.info("A.R.C.H.I.E. (Virtual Insanity) | %s", " ".join(text for text in lines if isinstance(text, str)))
        for line in lines:
            archie.sentences.put((generation, line, time.perf_counter()))
        self.saying = (step, generation)
        self.due = None

    def context(self, question):
        progression = self.archie.progression
        if not progression.recording_seen or not ABOUT.search(question):
            return ""
        return NOTE + (WEATHER_NOTE if "02_laboratory" in progression.memories() else "")
