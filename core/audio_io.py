"""Playback with real pause/stop, and push-to-talk recording (sounddevice)."""

from collections import deque
import logging
import threading
import time

import numpy as np
import sounddevice as sd


def find_device(name, kind):
    """Return a device index whose name starts with `name` (case-insensitive), or None."""
    if not name:
        return None
    if str(name).isdigit():
        return int(name)
    wanted = name.casefold()
    for index, dev in enumerate(sd.query_devices()):
        channels = dev["max_input_channels"] if kind == "input" else dev["max_output_channels"]
        if channels > 0 and dev["name"].casefold().startswith(wanted):
            return index
    raise ValueError(f'Audio device "{name}" ({kind}) not found. List: START_ARCHIE_CORE.bat --list-devices')


def with_volume(samples, volume):
    """Louder than the original: peaks are rounded off instead of cut, which would crackle."""
    samples = samples * volume
    if volume > 1:
        size = np.abs(samples)
        loud = size > 0.8
        samples[loud] = np.sign(samples[loud]) * (0.8 + 0.19 * np.tanh((size[loud] - 0.8) / 0.19))
    return samples


class Player:
    """Plays queued float32 mono clips. pause() really pauses, stop() drops everything."""

    def __init__(self, rate, device=None, volume=1.0):
        self.rate = rate
        self.volume = volume
        self.clips = deque()     # (samples, marks)
        self.current = None
        self.marks = ()
        self.pos = 0
        self.paused = False
        self.held = False        # silent for now, see hold()
        self.fading = None       # the last sound before that
        self.lock = threading.Lock()
        self.idle = threading.Event()
        self.idle.set()
        self.stream = sd.OutputStream(
            samplerate=rate, channels=1, dtype="float32",
            device=find_device(device, "output"), callback=self._callback, blocksize=1024,
        )
        self.stream.start()

    def _callback(self, out, frames, _time, status):
        out.fill(0)
        if status:
            logging.debug("Audio status: %s", status)
        with self.lock:
            if self.paused:
                return
            if self.fading is not None:
                take = min(frames, len(self.fading))
                out[:take, 0] = with_volume(self.fading[:take], self.volume)
                self.fading = self.fading[take:] if take < len(self.fading) else None
                return
            if self.held:
                if self.current is None and not self.clips:
                    self.idle.set()
                return
            filled = 0
            while filled < frames:
                if self.current is None:
                    if not self.clips:
                        self.idle.set()
                        return
                    (self.current, self.marks), self.pos = self.clips.popleft(), 0
                take = min(frames - filled, len(self.current) - self.pos)
                out[filled:filled + take, 0] = with_volume(self.current[self.pos:self.pos + take], self.volume)
                filled += take
                self.pos += take
                for at, event in self.marks:
                    if self.pos >= at:
                        event.set()
                if self.pos >= len(self.current):
                    self.current = None

    def enqueue(self, clip, marks=()):
        """marks: (position in samples, threading.Event to set once it was played up to there)"""
        with self.lock:
            self.clips.append((np.asarray(clip, dtype=np.float32), marks))
            self.idle.clear()

    def toggle_pause(self):
        with self.lock:
            self.paused = not self.paused
            return self.paused

    def stop(self):
        with self.lock:
            self.clips.clear()
            self.current = self.fading = None
            self.paused = False
            self.idle.set()

    def _ending(self, seconds):
        rest = self.current[self.pos:self.pos + max(1, int(seconds * self.rate))]
        return rest * np.linspace(1, 0, len(rest), dtype=np.float32)

    def hold(self, seconds=0.2):
        """He falls silent and nothing more is heard until release(). The clip he was in then starts over."""
        with self.lock:
            if self.held:
                return
            self.held = True
            if self.current is not None and self.pos:
                self.fading = self._ending(seconds)
                self.pos = 0
                for _, event in self.marks:
                    if hasattr(event, "again"):
                        event.again()

    def release(self):
        with self.lock:
            self.held = False

    def fade_out(self, seconds=0.2):
        """Like stop(), but he falls silent instead of being cut off."""
        with self.lock:
            self.clips.clear()
            if self.current is None or self.paused or self.held:
                self.current, self.paused = None, False
                self.idle.set()
                return
            self.fading, self.current = self._ending(seconds), None

    def busy(self):
        return not self.idle.is_set()

    def close(self):
        self.stream.stop()
        self.stream.close()


class PushToTalkRecorder:
    """Records 16 kHz mono while start()..stop() is active."""

    RATE = 16000
    BEFORE = 6    # blocks of 50 ms from before the key press: people speak while they press it
    AFTER_S = 0.2  # and let go while they still speak

    def __init__(self, device=None):
        self.frames = []
        self.before = deque(maxlen=self.BEFORE)
        self.recording = False
        self.turn = 0
        self.lock = threading.Lock()
        self.stream = sd.InputStream(
            samplerate=self.RATE, channels=1, dtype="float32",
            device=find_device(device, "input"), callback=self._callback, blocksize=800,
        )
        self.stream.start()

    def _callback(self, data, _frames, _time, _status):
        with self.lock:
            (self.frames if self.recording else self.before).append(data[:, 0].copy())

    def start(self, with_before=True):
        """with_before=False while he speaks, or his own last word ends up in the recording."""
        with self.lock:
            self.turn += 1
            self.frames = list(self.before) if with_before else []
            self.before.clear()
            self.recording = True

    def stop(self):
        """Waits AFTER_S first, so not on the key loop. None if the key was pressed again meanwhile."""
        turn = self.turn
        time.sleep(self.AFTER_S)
        with self.lock:
            if turn != self.turn:
                return None
            self.recording = False
            audio = np.concatenate(self.frames) if self.frames else np.zeros(0, np.float32)
            self.frames = []
        return audio

    def close(self):
        self.stream.stop()
        self.stream.close()
