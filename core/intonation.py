"""Livelier intonation: rises and falls of the voice get wider, tempo and timbre stay.

Runs before the voice effects, numpy/scipy on the CPU. The pitch is measured, its distance from the
speaker's usual pitch is stretched, and the voice is put together again period by period (PSOLA).
Upward movement is stretched fully, downward only half: a deep voice would start to creak.
"""

import numpy as np
from scipy.signal import butter, medfilt, sosfiltfilt

HOP_S, FRAME_S = 0.01, 0.045
LOWEST, HIGHEST = 55.0, 260.0     # Hz, range searched for the pitch
WIDEST = 9.0                      # semitones from the middle; beyond that it was measured wrongly
UNVOICED_S = 0.008


def pitch(audio, rate):
    """Pitch in Hz every 10 ms, 0 where there is none."""
    size, hop = int(FRAME_S * rate), int(HOP_S * rate)
    if len(audio) < size:
        return np.zeros(0)
    low = sosfiltfilt(butter(4, 900 / (rate / 2), output="sos"), audio)
    starts = np.arange(0, len(audio) - size + 1, hop)
    index = starts[:, None] + np.arange(size)
    frames, loud = low[index], np.sqrt(np.mean(audio[index] ** 2, axis=1))
    window = np.hanning(size)
    fft = 2 ** int(np.ceil(np.log2(2 * size)))
    longest = int(rate / LOWEST)

    def correlation(x):
        full = np.fft.irfft(np.abs(np.fft.rfft(x, fft, axis=-1)) ** 2, axis=-1)[..., :longest + 2]
        return full / (full[..., :1] + 1e-12)
    curve = correlation((frames - frames.mean(axis=1, keepdims=True)) * window) / correlation(window)
    found = np.zeros(len(starts))
    first = int(rate / HIGHEST)
    inner = curve[:, first:longest]
    peaks = (inner > curve[:, first - 1:longest - 1]) & (inner >= curve[:, first + 1:longest + 1])
    height = np.where(peaks, inner, 0.0)
    best = height.max(axis=1)
    # The shortest period that is nearly as good as the best one, or every second period is taken.
    lag = first + np.argmax(height > 0.88 * best[:, None], axis=1)
    voiced = (best > 0.45) & (loud > 0.08 * np.percentile(loud, 95))
    found[voiced] = rate / lag[voiced]
    return np.where(voiced, medfilt(found, 5), 0.0)


def spread(contour):
    """How far the pitch moves, as standard deviation in semitones."""
    steps = contour[contour > 0]
    if len(steps) < 15:
        return 0.0
    steps = 12 * np.log2(steps / np.median(steps))
    return float(np.std(steps[np.abs(steps) < 11]))


def widen(audio, rate, amount):
    """amount: 1 = unchanged, 1.3 = rises are 30 percent higher. Same length as the input."""
    x = np.asarray(audio, dtype=np.float64)
    contour = pitch(x, rate) if amount != 1 else np.zeros(0)
    voiced = contour > 0
    if voiced.sum() < 15:
        return np.asarray(audio, dtype=np.float32)
    middle = np.median(contour[voiced])
    steps = np.zeros(len(contour))
    steps[voiced] = 12 * np.log2(contour[voiced] / middle)
    voiced &= np.abs(steps) <= WIDEST
    shift = np.where(steps > 0, amount - 1, (amount - 1) / 2) * steps * voiced
    shift = np.convolve(np.pad(shift, 2, mode="edge"), np.ones(5) / 5, "valid")
    at = ((np.arange(len(contour)) * HOP_S + FRAME_S / 2) * rate)

    def frame(position):
        return min(len(contour) - 1, max(0, round((position - at[0]) / (HOP_S * rate))))
    smooth = sosfiltfilt(butter(2, 500 / (rate / 2), output="sos"), x)
    side = 1 if np.max(smooth) >= -np.min(smooth) else -1

    # One mark per period, on its strongest point
    marks, periods, spoken = [], [], []
    position = 0.0
    while position < len(x):
        k = frame(position)
        period = rate / contour[k] if voiced[k] else UNVOICED_S * rate
        mark = int(position)
        if voiced[k]:
            reach = int(0.5 * period if not (spoken and spoken[-1]) else 0.2 * period)
            start = max(0, mark - reach)
            mark = start + int(np.argmax(side * smooth[start:mark + reach + 1]))
            if marks and mark <= marks[-1] + 0.4 * period:
                mark = int(marks[-1] + period)
        marks.append(mark)
        periods.append(period)
        spoken.append(bool(voiced[k]))
        position = mark + period
    marks = np.array(marks)

    out, weight = np.zeros(len(x)), np.zeros(len(x))
    position, last = float(marks[0]), len(marks) - 1
    while position < len(x):
        nearest = int(np.searchsorted(marks, position))
        if nearest > last or (nearest and position - marks[nearest - 1] < marks[nearest] - position):
            nearest -= 1
        half = int(periods[nearest])
        centre = int(round(position))
        if not spoken[nearest]:
            centre = int(marks[nearest])
        begin = max(-half, -centre, -int(marks[nearest]))
        end = min(half, len(x) - centre, len(x) - int(marks[nearest]))
        if end > begin:
            window = 0.5 + 0.5 * np.cos(np.pi * np.arange(begin, end) / half)
            out[centre + begin:centre + end] += window * x[marks[nearest] + begin:marks[nearest] + end]
            weight[centre + begin:centre + end] += window
        if spoken[nearest]:
            # The real distance to the next mark, so that an unchanged voice stays exactly as it was.
            spacing = marks[nearest + 1] - marks[nearest] if nearest < last else periods[nearest]
            position += spacing / 2 ** (shift[frame(position)] / 12)
        else:
            position = float(marks[nearest + 1]) if nearest < last else len(x)
    out = np.where(weight > 0.05, out / np.maximum(weight, 0.05), x)
    return out.astype(np.float32)
