"""Original grooves and two procedural drum kits. Beat offsets use quarter notes."""

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
TAU = 2 * np.pi
DRUMS = {
    36: "kick",
    37: "rim",
    38: "snare",
    39: "clap",
    41: "floor",
    42: "closed",
    45: "low",
    46: "open",
    48: "high",
    49: "crash",
    54: "tambourine",
    62: "conga",
    70: "maracas",
    75: "claves",
}
# Original patterns, not transcriptions. Quarter notes from the start of the bar.
BEATS = {
    "rock1": {36: [0, 2, 2.5], 38: [1, 3], 42: np.arange(0, 4, 0.5)},
    "rock2": {36: [0, 0.75, 1.5, 2.5], 38: [1, 3], 42: [0, 0.5, 1, 1.5, 2, 2.5, 3], 46: [3.5]},
    "slowrock": {36: [0, 2, 8 / 3], 38: [1, 3], 42: np.arange(12) / 3},
    "country": {36: [0, 2], 37: [1, 3], 42: [0, 1, 2, 3], 54: [0.5, 1.5, 2.5, 3.5]},
    "swing": {36: [0, 2], 37: [1, 3], 42: [0, 1, 5 / 3, 2, 3, 11 / 3], 62: [2 + 2 / 3]},
    "disco": {
        36: [0, 1, 2, 3],
        39: [1, 3],
        42: [0, 1, 2, 3],
        46: [0.5, 1.5, 2.5, 3.5],
        54: [1.75, 3.75],
    },
    "hiphop": {
        36: [0, 1.75, 2.5, 3.25],
        38: [2],
        39: [2.018],
        42: [0, 0.5, 1, 1.25, 1.5, 1.75, 2, 2.5, 3, 3.5, 3.625, 3.75, 3.875],
    },
    "funk": {
        36: [0, 0.75, 2.5, 3.75],
        38: [1, 3],
        37: [1.75, 2.75],
        42: [0, 0.5, 0.75, 1, 1.25, 1.5, 2, 2.25, 2.5, 3, 3.5],
        46: [3.75],
    },
    "bossanova": {36: [0, 1.5, 2, 3.5], 37: [0, 1.5, 3], 70: np.arange(0, 4, 0.5), 62: [0.75, 2.5]},
    "waltz": {36: [0], 37: [1, 2], 42: np.arange(0, 3, 0.5), 54: [2.5]},
}
# Chord accents and bass motion for automatic accompaniment.
COMP = {
    "rock1": ([0, 1.5, 2, 3.5], [(0, 0), (2, 7)]),
    "rock2": ([0.5, 1, 2.5, 3], [(0, 0), (1.5, 12), (2.5, 7)]),
    "slowrock": ([2 / 3, 1, 5 / 3, 8 / 3, 3, 11 / 3], [(0, 0), (2, 7)]),
    "country": ([1, 3], [(0, 0), (2, 7)]),
    "swing": ([2 / 3, 1, 2 + 2 / 3, 3], [(0, 0), (1, 7), (2, 12), (3, 7)]),
    "disco": ([0.5, 1.5, 2.5, 3.5], [(0, 0), (0.5, 12), (1.5, 7), (2, 0), (2.5, 12), (3.5, 7)]),
    "hiphop": ([0, 1.75, 3], [(0, 0), (1.75, 0), (2.5, 12)]),
    "funk": ([0.25, 0.75, 1.5, 2.25, 3.5], [(0, 0), (0.75, 12), (2.5, 7), (3.75, 12)]),
    "bossanova": ([0, 1.5, 2.5, 3.5], [(0, 0), (1.5, 7), (2, 7), (3.5, 0)]),
    "waltz": ([1, 2], [(0, 0)]),
}


def drums(style, rng, bar=0, fill=False):
    if style == "off":
        return
    end = 3 if style == "waltz" else 4
    for n, times in BEATS[style].items():
        if style == "bossanova" and bar % 2 and n == 37:
            times = [0.5, 2, 3.5]
        for t in times:
            if fill and t >= end - 1:
                continue
            v = {
                36: 0.94,
                38: 0.70,
                37: 0.49,
                39: 0.57,
                46: 0.31,
                54: 0.26,
                62: 0.36,
                70: 0.33,
            }.get(n, 0.42)
            if t % 1:
                v *= 0.76
            yield t, n, v * rng.uniform(0.94, 1.03)
    if fill:
        for i, n in enumerate([38, 48, 45, 41]):
            yield end - 1 + i / 4, n, 0.62 + 0.06 * i


def drum(n, rng, kit="om108"):
    if n not in DRUMS or kit not in ("om84", "om108"):
        raise ValueError((n, kit))
    old = kit == "om84"
    t = np.arange(round(SR * {49: 2.8, 46: 1.25, 36: 0.99, 41: 1.1}.get(n, 0.76))) / SR
    noise = rng.standard_normal(len(t))

    def band(low, high):
        return sosfilt(butter(2, [low, high], fs=SR, btype="band", output="sos"), noise)

    def ring(f, d, pitch=0):
        return np.sin(TAU * (f * t + pitch * (1 - np.exp(-42 * t)))) * np.exp(-d * t)

    if n in (36, 41, 45, 48, 62):
        f = {36: 54, 41: 88, 45: 121, 48: 168, 62: 339}[n] * (1.11 if old else 1)
        d = {36: 10, 41: 9, 45: 12, 48: 14, 62: 27}[n] * (1.24 if old else 1)
        pitch = 1.78 if n == 36 else 0.91
        y = 0.91 * ring(f, d, pitch) + 0.15 * ring(f * 1.52, d * 1.91, 0.31)
        y += (0.04 if old else 0.106) * noise * np.exp(-220 * t)
    elif n in (37, 75):
        f = 473 if n == 37 else 1960
        y = 0.57 * ring(f, 71) + 0.29 * ring(f * 3.37, 114) + 0.17 * noise * np.exp(-179 * t)
    elif n == 38:
        y = (
            0.52 * ring(185 if old else 202, 25, 0.45)
            + 0.18 * ring(332, 32)
            + 0.48 * band(750, 9400) * np.exp(-(28 if old else 19) * t)
        )
    elif n == 39:
        amp = sum(
            np.where(t >= u, np.exp(-155 * np.maximum(0, t - u)), 0)
            for u in (0, 0.009, 0.019, 0.03)
        )
        y = band(780, 6300) * (0.52 * amp + 0.28 * np.exp(-16 * t))
    elif n == 70:
        y = band(4500, 13400) * 0.53 * (1 - np.exp(-360 * t)) * np.exp(-37 * t)
    else:
        d = {42: 54, 46: 9, 49: 2.8, 54: 19}[n] * (1.22 if old else 1)
        metal = sum(np.sin(TAU * t * z) for z in (3329, 4166, 5364, 6447, 8402, 10683))
        y = (
            band(4500 if n != 49 else 2600, 14900) * 0.35 + metal * (0.057 if old else 0.025)
        ) * np.exp(-d * t)
        if n == 54:
            y += 0.14 * ring(6780, 29) + 0.09 * ring(6920, 31)
        if n == 49:
            y *= 0.73 * (1 - 0.52 * np.exp(-41 * t))
    if old:
        y = sosfilt(butter(2, 7950, fs=SR, output="sos"), np.tanh(y * 1.45)) * 0.84
    return y * np.clip(t * 1900, 0, 1) * np.clip((t[-1] - t) * 100, 0, 1)


# Additional original arrangements inspired by the older panels.
BEATS.update(
    {
        "rock3": {36: [0, 1.5, 2.25], 38: [1, 3], 42: np.arange(0, 4, 0.5), 49: [0]},
        "march": {36: [0, 2], 38: [1, 2.75, 3, 3.75], 49: [0], 42: [0.5, 1.5, 2.5, 3.5]},
        "blues": {36: [0, 2], 38: [1, 3], 42: [0, 2 / 3, 1, 5 / 3, 2, 8 / 3, 3, 11 / 3]},
        "jazz": {36: [0], 37: [1, 3], 42: [0, 1, 5 / 3, 2, 3, 11 / 3], 46: [2 + 2 / 3]},
        "latin": {36: [0, 2.5], 75: [0, 1.5, 3], 62: [0.75, 2, 3.5], 70: np.arange(0, 4, 0.5)},
        "samba": {
            36: [0, 0.75, 2, 2.75],
            37: [1, 3],
            62: [0.5, 1.5, 3.5],
            70: np.arange(0, 4, 0.25),
        },
        "bluegrass": {36: [0, 2], 37: [1, 3], 42: np.arange(0, 4, 0.5), 54: [1, 3]},
        "foxtrot": {36: [0, 2], 37: [1, 3], 42: [0.5, 1.5, 2.5, 3.5]},
        "tango": {36: [0, 1, 2, 3.5], 38: [2.75, 3], 37: [0.5, 1.5], 42: np.arange(0, 4, 1)},
    }
)
for other, source in [
    ("rock3", "rock2"),
    ("march", "country"),
    ("blues", "slowrock"),
    ("jazz", "swing"),
    ("latin", "bossanova"),
    ("samba", "bossanova"),
    ("bluegrass", "country"),
    ("foxtrot", "country"),
    ("tango", "rock1"),
]:
    COMP[other] = COMP[source]
