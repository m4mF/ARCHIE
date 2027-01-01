"""A.R.C.H.I.E. voice effects chain (numpy/scipy, runs on the CPU).

Chain: livelier intonation (intonation.py) -> high-pass -> low-pass -> presence EQ -> shimmer -> detuned echoes -> metallic early reflections ->
comb resonance -> ring modulation -> bit/rate crush -> chorus/doubler ->
saturation -> short room -> loudness match + soft limit.

Pick a preset with "effect_preset" in config.json and fine-tune single values
with "effect_tweaks". Three dials work on every preset: "effect_echo" (strength of all
echoes), "effect_echo_length" (how far apart they are and how long they last) and
"effect_synthetic" (the artificial shimmer), 1.0 = as designed. "effect_intonation"
widens the rises and falls of the voice, 1.0 = as spoken. All presets stay intelligible: every effect is mixed in,
the dry voice always carries the words.
"""

import numpy as np
from scipy.signal import butter, lfilter, sosfilt

from intonation import widen

DEFAULTS = {
    "enabled": True,
    "intonation": 1.0,           # dial: 1.4 = rises are 40 percent higher
    "echo": 1.0,                 # dial: strength of all echoes
    "echo_length": 1.0,          # dial: 0.5 = half as long, 2 = twice as long
    "synthetic": 1.0,            # dial: strength of copies, resonators, comb and ring
    "copies": [],                # [[ms, gain, cents], ...]: the same voice again, finely detuned
    "resonators": [],            # [[ms, feedback, gain], ...]: short ringing = metal
    "glass": 0.0,                # a quiet copy one octave up, only its bright part
    "echoes": [],                # [[ms, gain, cents], ...]: delayed and detuned copies
    "echo_band_hz": [160.0, 6000.0],
    "highpass_hz": 130.0,
    "lowpass_hz": 9000.0,
    "presence_db": 0.0,          # peak around presence_hz, adds clarity/edge
    "presence_hz": 3200.0,
    "reflections": [[7, 0.27], [12, -0.18], [19, 0.13], [28, -0.08], [39, 0.05]],
    "reflection_band_hz": [650.0, 4200.0],
    "comb_ms": 0.0,              # 0 = off. Short feedback delay = metallic ring
    "comb_feedback": 0.0,
    "comb_mix": 0.0,
    "ring_hz": 0.0,              # 0 = off. Ring modulator, robotic edge
    "ring_mix": 0.0,
    "crush_bits": 0,             # 0 = off. Fewer bits = digital grit
    "crush_downsample": 1,       # 1 = off. Sample-and-hold factor
    "crush_mix": 0.0,
    "chorus_mix": 0.12,
    "chorus_depth_ms": 1.8,
    "chorus_rate_hz": 0.35,
    "drive": 0.0,                # 0 = off. Saturation amount
    "room_mix": 0.08,
    "room_decay": 0.35,
    "output_gain": 0.9,
}

PRESETS = {
    # Clean corporate uplink: polished, slightly metallic, closest to a plain voice.
    "uplink": {},
    # Neural link: resonant metal ring and a faint machine double, like a voice
    # living inside V's head.
    "neural": {
        "presence_db": 3.0,
        "comb_ms": 3.1, "comb_feedback": 0.55, "comb_mix": 0.22,
        "ring_hz": 55.0, "ring_mix": 0.08,
        "chorus_mix": 0.22, "chorus_depth_ms": 2.6, "chorus_rate_hz": 0.6,
        "room_mix": 0.05,
    },
    # Holo call: narrower band and a little digital grit, like a transmission
    # coming through a holo call.
    "holo": {
        "highpass_hz": 260.0, "lowpass_hz": 6500.0, "presence_db": 4.0, "presence_hz": 2500.0,
        "crush_bits": 10, "crush_downsample": 2, "crush_mix": 0.35,
        "chorus_mix": 0.08, "drive": 0.35, "room_mix": 0.03,
    },
    # Deep core: darker and larger, a calm intelligence in a big machine,
    # with slow shimmer and a longer metallic space.
    "core": {
        "highpass_hz": 90.0, "lowpass_hz": 7500.0, "presence_db": -1.5,
        "reflections": [[9, 0.32], [16, -0.22], [24, 0.17], [35, -0.12], [51, 0.08], [70, -0.05]],
        "reflection_band_hz": [400.0, 3200.0],
        "comb_ms": 7.5, "comb_feedback": 0.4, "comb_mix": 0.12,
        "chorus_mix": 0.18, "chorus_depth_ms": 3.5, "chorus_rate_hz": 0.18,
        "room_mix": 0.16, "room_decay": 0.5,
    },
    # The four below are made for the deeper release voice: an advanced intelligence. It speaks
    # as naturally as before, only the sound is artificial. All share layered echoes so short
    # (below about 40 ms) that they melt into the voice instead of trailing behind it.
    # Swarm (ARCHIE's voice): dense and even, seven echoes within 20 ms.
    "swarm": {
        "highpass_hz": 80.0, "presence_db": 3.0,
        "copies": [[4, 0.35, 7], [7, 0.35, -8]],
        "echoes": [[4, 0.38, 9], [6, 0.33, -11], [8.5, 0.27, 14], [11, 0.21, -16], [14, 0.15, 12], [17, 0.10, -9],
                   [20, 0.06, 15]],
        "reflections": [], "chorus_mix": 0.0, "room_mix": 0.0,
    },
    # Glass: clear and bright, fewer echoes with a fine shimmer above the voice.
    "glass": {
        "highpass_hz": 95.0, "presence_db": 4.0, "presence_hz": 3800.0,
        "copies": [[5, 0.30, 9]], "glass": 0.55,
        "echoes": [[9, 0.30, 12], [16, 0.23, -14], [25, 0.15, 18], [36, 0.08, -20]],
        "echo_band_hz": [700.0, 9000.0],
        "reflections": [], "chorus_mix": 0.0, "room_mix": 0.0,
    },
    # Alloy: dark and metallic, the voice rings briefly like a metal body.
    "alloy": {
        "highpass_hz": 75.0, "presence_db": 3.0, "presence_hz": 2600.0,
        "copies": [[6, 0.30, -10]],
        "resonators": [[2.3, 0.72, 0.42], [3.7, 0.68, -0.38], [5.9, 0.60, 0.30]],
        "echoes": [[8, 0.32, -8], [14, 0.25, 10], [22, 0.17, -13], [31, 0.09, 11]],
        "echo_band_hz": [160.0, 4200.0],
        "reflections": [], "chorus_mix": 0.0, "room_mix": 0.0,
    },
    # Overmind: all of it, the densest and largest one.
    "overmind": {
        "highpass_hz": 75.0, "presence_db": 5.0,
        "copies": [[4, 0.40, 10], [7, 0.40, -12], [11, 0.30, 17]], "glass": 0.35,
        "resonators": [[2.9, 0.68, 0.28], [4.7, 0.62, -0.24]],
        "echoes": [[8, 0.36, 12], [13, 0.31, -15], [19, 0.25, 20], [26, 0.18, -22], [34, 0.12, 25], [43, 0.07, -25]],
        "reflections": [], "chorus_mix": 0.0, "room_mix": 0.0,
    },
}


def settings_for(preset="uplink", tweaks=None):
    if preset not in PRESETS:
        raise ValueError(f"Unknown effect_preset {preset!r}. Available: {', '.join(PRESETS)}")
    return {**DEFAULTS, **PRESETS[preset], **(tweaks or {})}


def _peak_sos(rate, freq, gain_db, q=0.9):
    """RBJ peaking EQ as one second-order section."""
    a = 10 ** (gain_db / 40)
    w = 2 * np.pi * freq / rate
    alpha = np.sin(w) / (2 * q)
    b0, b1, b2 = 1 + alpha * a, -2 * np.cos(w), 1 - alpha * a
    a0, a1, a2 = 1 + alpha / a, -2 * np.cos(w), 1 - alpha / a
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]])


def _detuned(x, rate, cents, grain_ms=10.0):
    """The same words slightly higher or lower: two reading heads that take turns. The copy
    lags by half a grain on average, so a long grain would be an echo of its own."""
    speed = 2 ** (cents / 1200) - 1
    if not speed:
        return x
    n, grain = np.arange(len(x)), rate * grain_ms / 1000
    phase = (n * abs(speed) / grain) % 1.0
    out = np.zeros(len(x))
    for shift in (0.0, 0.5):
        p = (phase + shift) % 1.0
        delay = grain * (1 - p if speed > 0 else p)
        out += np.sin(np.pi * p) ** 2 * np.interp(n - delay, n, x, left=0.0)
    return out


def trim_silence(audio, rate, before_s=0.1, after_s=0.25):
    """Only this much silence stays around what is spoken. The voice adds up to half a second on each side."""
    size = np.abs(audio)
    loud = np.flatnonzero(size > 0.015 * size.max(initial=0.0))
    if not loud.size:
        return audio
    clip = audio[max(0, loud[0] - int(before_s * rate)):loud[-1] + int(after_s * rate)].copy()
    fade = min(len(clip), int(0.02 * rate))
    clip[len(clip) - fade:] *= np.linspace(1, 0, fade, dtype=clip.dtype)
    return clip


class VoiceEffects:
    def __init__(self, rate, settings=None, preset=None):
        self.rate = rate
        self.s = settings_for(preset, settings) if preset else dict(DEFAULTS, **(settings or {}))
        nyq = rate / 2
        self.hp = butter(2, self.s["highpass_hz"] / nyq, "highpass", output="sos")
        self.lp = butter(2, min(self.s["lowpass_hz"], nyq * 0.95) / nyq, "lowpass", output="sos")
        self.presence = (_peak_sos(rate, self.s["presence_hz"], self.s["presence_db"])
                         if self.s["presence_db"] else None)
        lo, hi = self.s["reflection_band_hz"]
        self.band = butter(2, [lo / nyq, min(hi, nyq * 0.95) / nyq], "bandpass", output="sos")
        lo, hi = self.s["echo_band_hz"]
        self.echo_band = butter(1, [lo / nyq, min(hi, nyq * 0.95) / nyq], "bandpass", output="sos")
        self.bright = butter(2, min(2500.0, nyq * 0.5) / nyq, "highpass", output="sos")
        self.intonation = min(2.0, max(1.0, float(self.s["intonation"])))
        self.echo = max(0.0, float(self.s["echo"]))
        self.echo_length = max(0.0, float(self.s["echo_length"]))
        self.synthetic = max(0.0, float(self.s["synthetic"]))
        # Short room: a few decaying taps between 20 and 60 ms.
        self.room_taps = [(int(rate * ms / 1000), self.s["room_decay"] ** i)
                          for i, ms in enumerate((23, 31, 43, 59), start=1)]

    def process(self, audio):
        """audio: float32 mono in [-1, 1]. Returns processed float32."""
        x = np.asarray(audio, dtype=np.float32)
        s = self.s
        if not s["enabled"] or x.size == 0:
            return x
        dry_rms = float(np.sqrt(np.mean(x * x)) + 1e-9)
        spoken = len(x)
        x = widen(x, self.rate, self.intonation)
        if s["echoes"] and self.echo:  # room for the last echo to fade
            x = np.concatenate([x, np.zeros(int(self.rate * (max(e[0] for e in s["echoes"]) * self.echo_length + 60) / 1000), np.float32)])
        y = sosfilt(self.hp, x)
        y = sosfilt(self.lp, y)
        if self.presence is not None:
            y = sosfilt(self.presence, y)

        shimmer = np.zeros_like(y)
        if self.synthetic:
            for ms, gain, cents in s["copies"]:
                d = int(self.rate * ms / 1000)
                if d < len(y):
                    shimmer[d:] += gain * _detuned(y, self.rate, cents)[:len(y) - d]
            for ms, feedback, gain in s["resonators"]:
                a = np.zeros(max(1, round(self.rate * ms / 1000)) + 1)
                a[0], a[-1] = 1.0, -feedback
                shimmer += gain * lfilter([1.0], a, sosfilt(self.band, y)) * np.sqrt(1 - feedback ** 2)
            if s["glass"]:
                shimmer += s["glass"] * sosfilt(self.bright, _detuned(y, self.rate, 1200, 30.0))
        y = y + self.synthetic * shimmer

        if s["echoes"] and self.echo:
            source, layers = sosfilt(self.echo_band, y), np.zeros_like(y)
            for ms, gain, cents in s["echoes"]:
                d = int(self.rate * max(1.0, ms * self.echo_length - 5) / 1000)  # 5 ms lag in _detuned
                if d < len(y):
                    layers[d:] += self.echo * gain * _detuned(source, self.rate, cents)[:-d]
            y = y + layers

        band = sosfilt(self.band, y)
        refl = np.zeros_like(y)
        for ms, gain in s["reflections"]:
            d = int(self.rate * ms * self.echo_length / 1000)
            if 0 < d < len(y):
                refl[d:] += self.echo * gain * band[:-d]
        y = y + refl

        if s["comb_ms"] > 0 and s["comb_mix"] > 0:
            d = max(1, int(self.rate * s["comb_ms"] / 1000))
            fb = float(s["comb_feedback"])
            a = np.zeros(d + 1)
            a[0], a[d] = 1.0, -fb
            wet = lfilter([1.0 - fb], a, sosfilt(self.band, y))
            y = y + self.synthetic * s["comb_mix"] * wet

        if s["ring_hz"] > 0 and s["ring_mix"] > 0:
            n = np.arange(len(y))
            carrier = np.sin(2 * np.pi * s["ring_hz"] * n / self.rate)
            ring = min(0.5, s["ring_mix"] * self.synthetic)
            y = (1 - ring) * y + ring * 2 * y * carrier

        if s["crush_mix"] > 0 and (s["crush_bits"] or s["crush_downsample"] > 1):
            wet = y.copy()
            k = int(s["crush_downsample"])
            if k > 1:
                wet = np.repeat(wet[::k], k)[:len(y)]
            if s["crush_bits"]:
                peak = float(np.abs(wet).max()) + 1e-9
                steps = 2 ** (int(s["crush_bits"]) - 1)
                wet = np.round(wet / peak * steps) / steps * peak
            wet = sosfilt(self.lp, wet)
            y = (1 - s["crush_mix"]) * y + s["crush_mix"] * wet

        mix = s["chorus_mix"]
        if mix > 0:
            n = np.arange(len(y))
            depth = self.rate * s["chorus_depth_ms"] / 1000
            delay = depth * (1.5 + np.sin(2 * np.pi * s["chorus_rate_hz"] * n / self.rate))
            idx = n - delay
            idx0 = np.clip(np.floor(idx).astype(np.int64), 0, len(y) - 1)
            frac = idx - np.floor(idx)
            idx1 = np.clip(idx0 + 1, 0, len(y) - 1)
            wet = (1 - frac) * y[idx0] + frac * y[idx1]
            wet[idx < 0] = 0
            y = (1 - mix) * y + mix * wet

        if s["drive"] > 0:
            g = 1 + 4 * s["drive"]
            peak = float(np.abs(y).max()) + 1e-9
            y = np.tanh(y / peak * g) / np.tanh(g) * peak

        room = s["room_mix"]
        if room > 0:
            tail = np.zeros_like(y)
            for d, g in self.room_taps:
                if d < len(y):
                    tail[d:] += g * y[:-d]
            y = y + room * tail

        # Match loudness to the dry voice, then soft-limit.
        y *= dry_rms / float(np.sqrt(np.mean(y[:spoken] ** 2)) + 1e-9)
        y = np.tanh(y * 1.2) / np.tanh(1.2)
        return np.clip(y * s["output_gain"], -0.99, 0.99).astype(np.float32)
