"""His first sound at the landfill: speech output fails, so his voice comes out in shreds without a word."""

import numpy as np

GRAIN_S = 0.045   # too short for a syllable
LENGTH_S = 2.4


def first_sound(clip, rate, seed=2077):
    """clip: anything said in his voice. Returns broken pieces of it, in the wrong order and partly backwards."""
    rng = np.random.default_rng(seed)
    size = int(GRAIN_S * rate)
    clip = clip[np.abs(clip) > 0.01] if np.any(np.abs(clip) > 0.01) else clip
    if len(clip) <= size:
        return np.zeros(0, np.float32)
    fade = np.minimum(1, np.minimum(np.arange(size), np.arange(size)[::-1]) / (0.004 * rate))
    pieces = []
    while len(pieces) * size < LENGTH_S * rate:
        start = rng.integers(0, len(clip) - size)
        grain = clip[start:start + size][::rng.choice((-1, 1))] * fade
        pieces += [grain * (rng.random() > 0.3)] * int(rng.integers(1, 5))  # it hangs, or drops out
    sound = np.concatenate(pieces)[:int(LENGTH_S * rate)]
    sound = np.round(np.repeat(sound[::4], 4) * 24) / 24                     # coarse, like a damaged line
    sound *= np.linspace(1, 0, len(sound)) ** 0.7
    return (0.6 * sound / max(np.abs(sound).max(), 1e-6)).astype(np.float32)
