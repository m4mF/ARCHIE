"""The noise when V wakes up at the landfill, in time with the red picture of the mod (from version 53 on, glitch.lua).

The mod says a second beforehand which part comes. The sound is played on an output of its own, because the one of his
voice is held back during scenes and is too dull for white noise. When it begins, glitch.json tells the mod in how many
seconds the first burst will be heard, and the picture follows that. Without an answer the mod shows the picture alone.
"""

import json
import logging
import threading
import time

import numpy as np
import sounddevice as sd

from audio_io import find_device, with_volume
from awakening import first_sound

FILE = "glitch.json"
RATE = 48000
LOUDNESS = 0.034   # m4mF's choice, preview 5
LEAD_S = {"begin": 0.6, "end": 1.8}  # silence before the first burst: the mod has to read the answer, see CALLS there
OPEN_S = 600       # the output is closed again after so long without a message
# Seconds from, to. The same as PARTS in glitch.lua, apart from the long one, which has no noise.
BURSTS = {"begin": ((1.0, 1.12), (1.4, 1.46), (1.72, 2.02), (2.3, 2.36)), "end": ((13.5, 13.62), (13.8, 13.92), (14.25, 14.31))}
SPEECH_FAILS = 3.0  # his first sound, with the first line of the error


def white_noise(count, rng):
    """Up to 20 kHz, always equally loud, with hard edges but without a click."""
    spectrum = np.fft.rfft(rng.normal(size=count))
    noise = np.fft.irfft(spectrum * (np.fft.rfftfreq(count, 1 / RATE) < 20000), count)
    ends = np.minimum(np.arange(count), np.arange(count)[::-1]) / (0.002 * RATE)
    return noise / np.sqrt(np.mean(noise ** 2)) * LOUDNESS * np.minimum(1, ends)


def sound(part, voice=None, seed=2077):
    """part: "begin" or "end". voice: his first sound at RATE."""
    rng, bursts = np.random.default_rng(seed), BURSTS[part]
    zero = bursts[0][0] - LEAD_S[part]
    clip = np.zeros(round((bursts[-1][1] - zero + 0.05) * RATE), np.float32)
    for start, stop in bursts:
        at, count = round((start - zero) * RATE), round((stop - start) * RATE)
        clip[at:at + count] = white_noise(count, rng)
    if part == "begin" and voice is not None and len(voice):
        clip = np.concatenate([clip, np.zeros(round((SPEECH_FAILS - zero) * RATE) - len(clip), np.float32), voice])
    return clip.astype(np.float32)


class Landfill:
    def __init__(self, event_files, device, volume, speak):
        """volume: function for the current volume. speak: function that returns (anything in his voice, its rate)."""
        self.paths = [path.with_name(FILE) for path in event_files]
        self.device, self.volume, self.speak = device, volume, speak
        self.lock = threading.Lock()
        self.stream = self.clip = self.answer = self.voice = None
        self.lead = 0
        self.pos, self.used_at, self.preparing = 0, 0, False

    def observe(self, event):
        part = event.get("part")
        if part == "stop":
            with self.lock:
                self.clip = self.answer = None
        elif part == "ready":
            threading.Thread(target=self._prepare, name="Landfill", daemon=True).start()
        elif part in BURSTS and self.volume() > 0 and self._open():
            clip = sound(part, self.voice)
            with self.lock:
                self.clip, self.pos, self.answer, self.lead = clip, 0, event.get("id"), LEAD_S[part]
            logging.info("Landfill | noise, %s", part)

    def _prepare(self):
        self._open()
        if self.voice is not None or self.preparing:
            return
        self.preparing = True
        try:
            clip, rate = self.speak()
            shreds = first_sound(clip, rate)
            self.voice = np.interp(np.arange(len(shreds) * RATE // rate) * rate / RATE, np.arange(len(shreds)), shreds).astype(np.float32)
        except Exception as error:
            logging.warning("Landfill | his first sound cannot be made: %s", error)
        finally:
            self.preparing = False

    def _open(self):
        self.used_at = time.monotonic()
        with self.lock:
            if self.stream:
                return True
            try:
                self.stream = sd.OutputStream(samplerate=RATE, channels=1, dtype="float32", device=find_device(self.device, "output"),
                                              callback=self._callback, blocksize=480)
                self.stream.start()
            except Exception as error:
                self.stream = None
                logging.warning("Landfill | no output for the noise: %s", error)
                return False
        threading.Thread(target=self._close_later, name="Landfill output", daemon=True).start()
        return True

    def _close_later(self):
        while time.monotonic() - self.used_at < OPEN_S:
            time.sleep(1)
        with self.lock:
            stream, self.stream, self.clip = self.stream, None, None
        stream.close()

    def _callback(self, out, frames, _time, _status):
        out.fill(0)
        if not self.lock.acquire(blocking=False):  # only for a moment; opening the output must not wait for itself
            return
        try:
            if self.clip is None:
                return
            if self.answer is not None:
                answer, self.answer = {"id": self.answer, "in": round(self.lead + self.stream.latency, 3)}, None
                threading.Thread(target=self._tell, args=(answer, time.monotonic()), daemon=True).start()
            piece = self.clip[self.pos:self.pos + frames]
            out[:len(piece), 0] = with_volume(piece, min(1, self.volume()))
            self.pos += frames
            if self.pos >= len(self.clip):
                self.clip = None
        finally:
            self.lock.release()

    def _tell(self, answer, since):
        """The mod has laid the file down; the newest one belongs to the running game."""
        found = []
        for path in self.paths:
            try:
                found.append((path.stat().st_mtime, path))
            except OSError:
                continue
        if not found:
            return
        answer["in"] = round(answer["in"] - (time.monotonic() - since), 3)
        try:
            with max(found)[1].open("r+b", buffering=0) as file:
                file.write(json.dumps(answer).encode("utf-8"))
                file.truncate()
        except OSError as error:
            logging.warning("Landfill | the mod cannot be told: %s", error)
