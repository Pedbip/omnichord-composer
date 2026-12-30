"""Portable OM-84 voicing. Smooth register curves, no private samples or per-note tables."""

from functools import lru_cache

import analog
import numpy as np
from scipy import signal

VOICES = ("pulse", "trem", "steady", "bass")


def offset(beat, bpm):
    """Short sequencer lag after the downbeat, bounded even at slow tempos."""
    if beat == 0:
        return 0.0
    return min(0.012, 0.0008 + (0.6 / bpm + 0.001) * np.exp(-beat / 7.5))


@lru_cache(maxsize=512)
def partials(name, note):
    """Log-frequency rolloff with separate odd and even harmonic ladders."""
    h = np.arange(1, 33)
    x = np.log2(h)
    even = h % 2 == 0
    freq = 440 * 2 ** ((note - 69) / 12)
    z = np.maximum(0, np.log2(freq * h / 3200))
    y = np.clip((note - 69) / 12, -1.75, 3.7)
    start = None
    if name == "bass":
        y = np.clip((note - 45) / 12, -0.75, 0.75)
        # As the note fades the even harmonics rise relative to the fundamental.
        start = 1 - 11.2 * x - 0.7 * x * x - 1.5 * y + y * y - 1.4 * x * y
        start += even * np.minimum(-5, -31.4 + 6.5 * x + 6.9 * y)
        db = -0.6 - 10.3 * x - 1.25 * x * x - 0.3 * y + 0.6 * y * y - 2.45 * x * y
        db += even * np.minimum(-3, -15.5 + 4.45 * x + 4.9 * y)
        attack, decay = 0.007, 0.19 - 0.015 * y
    elif name == "steady":
        y = min(y, 0.9)
        db = -0.35 - 7.8 * x - 1.2 * x * x - 0.55 * y + 0.17 * y * y - 2.46 * x * y
        db += even * (-11.6 + 0.38 * x - 1.2 * y)
        attack, decay = 0.0024, 0
    elif name == "pulse":
        y = max(-1.25, y)
        db = -1.8 - 5.7 * x - 1.6 * x * x + 1.3 * y - 0.43 * y * y - 3.4 * x * y
        db += even * (-2.3 - 0.5 * y) - 2.25 * z * z
        attack, decay = 0.0036, 0.75 - 0.065 * np.tanh(y)
    elif name == "trem":
        y = max(-1.25, y)
        db = -2.8 + x - 4.5 * x * x + 7.3 * y - 3.3 * y * y - 9.1 * x * y
        db += even * (-3.3 + 0.5 * x + 0.25 * y) + 7.1 * z * z
        db = np.minimum(db, -4 * x - 14 * z)
        start = 6.15 - 9.6 * x - 1.8 * x * x - 1.85 * y - 2.82 * y * y - 4.33 * x * y
        start += even * (-6.17 + 2.34 * x + 2.9 * y) + 7.88 * z * z
        start = np.minimum(start, -4 * x - 14 * z)
        attack, decay = 0.0043, 0.80 - 0.09 * np.tanh(y)
    else:
        raise ValueError(f"Unknown OM-84 layer {name}")

    def weights(levels):
        return 10 ** (np.where(h == 1, 0, np.clip(levels, -90, -3)) / 20)

    # Shared divider phase and gentle filter delay. The engine handles the Nyquist limit.
    values = {
        "attack": attack,
        "decay": decay,
        "weights": weights(db),
        "phases": -np.pi / 2 - 0.5 * np.arctan(h * freq / 1200),
    }
    if start is not None:
        values.update(attackWeights=weights(start))
    return values


def electronic(name, note, gate, sustain, a4, start, vibrato, cfg, drift=1):
    spec = partials(name, note)
    release = {"bass": 0.073, "steady": 0.05}.get(name, 0.17 * sustain)
    t = np.arange(round(analog.SR * (gate + min(4.5, release * 7.5)))) / analog.SR
    f = a4 * 2 ** ((note - 69) / 12)
    bend = 1.32 * np.sin(2 * np.pi * 0.39 * (start + t)) + 0.6 * np.sin(
        2 * np.pi * 4.73 * (start + t)
    )
    phase = 2 * np.pi * f * (t + drift * 0.000032 * bend)
    if vibrato:
        phase += f * (2 ** (vibrato / 1200) - 1) / 5.1 * np.sin(2 * np.pi * 5.1 * (start + t))
    phase -= phase[0]
    y = np.zeros_like(t)
    if "attackWeights" in spec:
        u = np.clip((t - 0.055) / 0.125, 0, 1)
        mix = 1 - u * u * (3 - 2 * u)
    for h, level in enumerate(spec["weights"], 1):
        if h * f > 0.45 * analog.SR:
            break
        if "attackWeights" in spec:
            level = level + (spec["attackWeights"][h - 1] - level) * mix
        y += level * cfg["brightness"] ** np.log2(h) * np.cos(h * phase + spec["phases"][h - 1])
    env = -np.expm1(-t / (spec["attack"] * cfg["attack"])) * np.exp(
        -np.maximum(t - gate, 0) / release
    )
    if spec["decay"]:
        env *= np.exp(-t / (spec["decay"] * sustain * cfg["decay"]))
    if name == "trem":
        depth = cfg["tremoloDepth"]
        env *= 1 - depth + depth * np.sin(2 * np.pi * cfg["tremoloHz"] * (start + t))
    env *= np.clip((len(t) / analog.SR - t) * 100, 0, 1)
    return analog.measured_input(y * env * min(1.0, (740 / f) ** 0.47))


def chord(notes, gate, a4, cfg, root=True):
    """Divider organ with a broad midrange formant and a stronger sub-octave root."""
    t = np.arange(round(analog.SR * (gate + 0.66))) / analog.SR
    y = np.zeros_like(t)
    if root:
        f0 = a4 * 2 ** ((notes[0] - 81) / 12)
        phase = 2 * np.pi * f0 * t
        y += 1.31 * (
            np.sin(phase)
            + 0.105 * np.sin(3 * phase)
            + 0.035 * np.sin(5 * phase)
            + 0.016 * np.sin(7 * phase)
        )
    for n in notes:
        f = a4 * 2 ** ((n - 69) / 12)
        for h in range(1, min(52, int(0.45 * analog.SR / f) + 1), 2):
            hz = h * f
            # Square-wave divider into a rising high-pass response and treble rolloff.
            shelf = hz**2 / (hz**2 + (920 / cfg["brightness"]) ** 2)
            gain = (0.15 + 0.93 * shelf) / h / np.sqrt(1 + (hz / 2450) ** 2.85)
            if not root:
                gain *= 2.2
            y += gain * np.sin(2 * np.pi * hz * t - 0.5 * np.arctan(hz / 960))
    y *= -np.expm1(-t / (0.006 * cfg["attack"])) * np.exp(-np.maximum(t - gate, 0) / 0.083)
    return analog.measured_input(y)


def color_hit(note, x):
    """Limit noise bandwidth without affecting the overall energy of a hit."""
    if note in (38, 42, 49):
        y = signal.sosfilt(signal.butter(5, 13900, fs=analog.SR, output="sos"), x)
        y = analog.peak(y, 12800, 3, 2.5)
        x = y * (np.linalg.norm(x) / np.linalg.norm(y))
    return analog.measured_input(x)
