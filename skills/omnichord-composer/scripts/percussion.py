"""Independent oscillator and noise kit, plus OM-84 cymbal articulation."""

import numpy as np
from rhythm import SR, drum
from scipy import signal

TAU = 2 * np.pi
# Integrated amplitudes for the five dry lanes. The score sets their relative levels.
ENERGY = {36: 0.163, 37: 0.023, 38: 0.037, 42: 0.0184, 49: 0.0205}
VARIANTS = {36: 2, 37: 1, 38: 2, 42: 3, 49: 2}


def noise(rng, count, color):
    """Filtered continuous noise with a broad metallic resonance."""
    white = rng.standard_normal(count)
    bright = signal.sosfilt(
        signal.butter(2, [9500 * color, 14300 * color], fs=SR, btype="band", output="sos"), white
    )
    wide = signal.sosfilt(
        signal.butter(2, [3600 * color, 14900 * color], fs=SR, btype="band", output="sos"), white
    )
    z = bright + 0.8 * wide
    return z / np.std(z)


def make_hit(note, kit, variation, seed, brightness=1.0, decay=1.0):
    """No samples, profiles or private library reads."""
    rng = np.random.default_rng([seed, note, variation])
    if kit != "om84" or note not in ENERGY:
        return drum(note, rng, kit)
    length = {36: 0.18, 37: 0.09, 38: 0.10, 42: 0.062, 49: 0.36}[note]
    t = np.arange(round(SR * length * decay)) / SR
    u = t / decay
    jitter = rng.uniform(0.997, 1.003)
    z = noise(rng, len(t), brightness)
    if note == 36:
        phase = TAU * (87.6 * jitter * t + 0.012 * np.exp(-u / 0.007))
        y = -np.cos(phase - 0.23) * np.exp(-u / 0.021)
        y += 0.022 * z * np.exp(-u / 0.009)
        y *= -np.expm1(-u / 0.0015)
    elif note == 38:
        phase = TAU * (255 * jitter * t + 0.17 * (1 - np.exp(-u / 0.006)))
        y = np.sin(phase - 0.4) * np.exp(-u / 0.0083)
        y += 0.18 * z * np.exp(-u / 0.010)
        y *= -np.expm1(-u / 0.0009)
    elif note == 37:
        y = (np.sin(TAU * 1898 * t) + 0.10 * z) * np.exp(-u / 0.0047) * (-np.expm1(-u / 0.00022))
    else:
        if note == 42:
            env = np.exp(-u / 0.0098 - (u / 0.021) ** 4) * (-np.expm1(-u / 0.00038))
        else:
            env = np.exp(-u / 0.057) * (-np.expm1(-u / 0.0025))
            if variation:
                env *= (-np.expm1(-u / 0.017)) ** 3
        y = z * env
    y -= np.mean(y)
    y[:8] *= np.linspace(0, 1, 8)
    y[-96:] *= np.linspace(1, 0, 96)
    return y * (ENERGY[note] * np.sqrt(SR) / np.linalg.norm(y))


def articulate(data, note, style, bpm, simultaneous):
    """Model attack, release and shared noise-path interactions on sequenced hits."""
    if not style:
        return data
    speed = np.clip((bpm - 120) / 100, -0.5, 0.65)
    if note == 36 and 49 in simultaneous:
        # The isolated kick has some hat bleed. Leave space for the slower noise envelope.
        return signal.sosfilt(signal.butter(4, 2400, fs=SR, output="sos"), data)
    if note == 38 and 49 in simultaneous:
        return signal.sosfilt(signal.butter(3, 4800, fs=SR, output="sos"), data)
    if note == 49:
        t = np.arange(len(data)) / SR
        if style in ("latin", "march", "swing", "waltz") and 38 not in simultaneous:
            # The quieter open stroke swells after the kick instead of striking with it.
            rise = {"waltz": 0.020, "march": 0.016, "latin": 0.014, "swing": 0.011}[style]
            rise *= 1 - 0.40 * speed
            return (
                data
                * (1 - np.exp(-np.maximum(0, t - rise * 0.6) / rise)) ** 2
                * (1.05 + 0.25 * speed)
                * (1 + 0.34 * np.clip((t - 0.04) / 0.05, 0, 1))
            )
        gain = {"country": 1.36, "rock2": 1.09, "tango": 1.05}.get(style, 1.0)
        return data * gain * (1 + 0.13 * speed) * (0.86 + 0.44 * np.clip(t / 0.075, 0, 1))
    if note == 42:
        # A second noise decay is strongest in the styles that alternate
        # open and closed hats. Its release depends on the sequencer speed.
        t = np.arange(max(len(data), round(0.085 * SR))) / SR
        gain = {
            "rock1": 1.12,
            "rock2": 1.23,
            "blues": 1.18,
            "disco": 1.29,
            "latin": 1.61,
            "country": 1.67,
            "swing": 1.42,
        }.get(style, 1.1)
        amount = {
            "country": 0.095,
            "latin": 0.085,
            "swing": 0.054,
            "waltz": 0.023,
            "disco": 0.020,
            "rock2": 0.010,
            "blues": 0.008,
            "rock1": 0.005,
        }.get(style, 0.009)
        if 38 in simultaneous:
            gain *= 0.76 if style in ("country", "latin", "swing", "waltz") else 0.17
        if 37 in simultaneous:
            gain *= 0.68
            amount *= 0.79
        if 36 in simultaneous:
            gain *= 0.77
            amount = max(amount, 0.018)
        dry = np.pad(data, (0, len(t) - len(data))) * gain * (1 + 0.16 * speed)
        excite = np.random.default_rng(int(abs(data[:200]).sum() * 100000))
        z = noise(excite, len(t), 1.0)
        release = (0.011 if amount > 0.038 else 0.0058) * (1 + 0.64 * speed)
        tail = np.clip((t - 0.007) / 0.009, 0, 1) * np.exp(-np.maximum(t - 0.019, 0) / release)
        y = dry + z * tail * amount * (1 + 0.41 * speed)
        y[-96:] *= np.linspace(1, 0, 96)
        return y
    return data
