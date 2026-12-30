"""Hybrid voice and signal path. See references/fidelity.md for sources and assumptions."""

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
TAU = 2 * np.pi
BANK = Path(__file__).resolve().parents[1] / "assets" / "bank"
BUTTONS = json.loads((BANK / "buttons.json").read_text(encoding="utf-8"))
KIT = {36: "bd", 37: "click", 38: "snare", 42: "hihat", 49: "ride"}
RESISTORS = (33,) * 4 + (24,) * 3 + (18,) * 3 + (10,) * 3
POLE = (1 / 22000 + 1 / 50000) / (TAU * 15e-9)
RESONANCE = 1 / (TAU * math.sqrt(0.047 * 0.22e-6))
COUPLING = 1 / (TAU * 8 * 470e-6)
VOICES = {"pulse", "harp27", "trem", "bass", "chord", "steady"}


@lru_cache(maxsize=5)
def percussion(note):
    data, rate = sf.read(BANK / f"drum_{KIT[note]}.flac")
    assert rate == 44100
    data = signal.resample_poly(data, 160, 147)
    data[:10] *= np.linspace(0, 1, 10)
    data[-96:] *= np.linspace(1, 0, 96)
    return data * {36: 1.45, 37: 1.18, 38: 1.05, 42: 1.45, 49: 1.2}[note]


@lru_cache(maxsize=32)
def button(key):
    x, rate = sf.read(BANK / "buttons.flac", start=BUTTONS[key]["frame"], frames=96000)
    assert rate == 24000
    return x


def extend(x, size):
    """Find a correlated seam within a held chord, then crossfade on every repeat."""
    if size <= len(x):
        return x[:size]
    end, width = len(x) - 1200, 4800
    ref = x[end - width : end]
    window = x[12000:60000]
    corr = signal.correlate(window, ref, "valid")
    energy = np.cumsum(np.r_[0.0, window**2])
    start = 12000 + np.argmax(corr / np.sqrt(1e-10 + energy[width:] - energy[:-width]))
    w = np.linspace(0, 1, width)
    joint = ref * (1 - w) + x[start : start + width] * w
    block = np.r_[joint, x[start + width : end - width]]
    return np.r_[x[: end - width], np.tile(block, 1 + size // len(block))][:size]


def recorded(key, gate, a4):
    length = round(SR * (gate + 0.66))
    down = a4
    x = extend(button(key), math.ceil(length * down / 880) + 1)
    y = signal.resample_poly(x, 880, down)[:length]
    t = np.arange(length) / SR
    env = -np.expm1(-t / 0.009) * np.exp(-np.maximum(0, t - gate) / 0.083)
    return 8.1 * y * env


def zone(library, name, n, radius):
    candidates = [k for voice, k in library if voice == name and abs(k - n) <= radius]
    return min(candidates, key=lambda k: (abs(k - n), k)) if candidates else None


def sampled(data, semitones, a4, gate, sus, vibrato, at):
    ratio = 2 ** (semitones / 12) * a4 / 440
    if ratio != 1:
        data = signal.resample_poly(data, 4096, round(4096 * ratio))
    rel = min(1.25, max(0.02, 0.17 * sus))
    y = data[: round((gate + rel * 7.5) * SR)].copy()
    t = np.arange(len(y)) / SR
    if vibrato:
        delta = (2 ** (vibrato / 1200) - 1) / (TAU * 5.1)
        pos = t + delta * (np.sin(TAU * 5.1 * (t + at)) - np.sin(TAU * 5.1 * at))
        y = np.interp(pos, t, y, right=0)
    y *= np.exp(-np.maximum(t - gate, 0) / rel)
    y[-192:] *= np.linspace(1, 0, min(len(y), 192))
    return y


@lru_cache(maxsize=512)
def table(name, harmonics):
    """Interpolate a period in the Fourier domain, retaining phase and removing DC."""
    if name == "divider":
        spectrum = np.zeros(51, complex)
        spectrum[1:50:2] = -50j / np.arange(1, 50, 2)
    else:
        spectrum = np.fft.rfft(np.fromfile(BANK / f"{name}.raw", "<f4"))
    spectrum[0] = 0
    spectrum[min(50, harmonics + 1) :] = 0
    y = np.fft.irfft(spectrum, 2048) * (2048 / 100)
    return np.r_[y, y[0]]


def oscillator(name, f, gate, sus, at, position, amount, vibrato):
    release = {"bass": 0.068, "chord": 0.082, "steady": 0.043}.get(name, 0.185 * sus)
    t = np.arange(round(SR * (gate + min(4.5, release * 8)))) / SR
    clock = at + t
    # Integrate a shared slow pitch fluctuation. Octaves remain phase locked.
    cycles = f * (
        clock
        + amount * (0.00019 * np.sin(TAU * 0.31 * clock) + 0.000026 * np.sin(TAU * 0.83 * clock))
    )
    cycles += f * (2 ** (vibrato / 1200) - 1) / (TAU * 5.1) * np.sin(TAU * 5.1 * clock)
    index = np.remainder(cycles, 1) * 2048
    i = index.astype(int)
    frac = index - i

    def wave(label):
        a = table(label, int(0.44 * SR / (f * 2 ** (abs(vibrato) / 1200))))
        return a[i] + frac * (a[i + 1] - a[i])

    variation = amount * 0.035 * np.sin(1.9 * position + 0.7)
    if name == "bass":
        attack, decay = 0.007, 0.78 * sus
        y = 1.12 * (wave("bass_base") + wave("bass_mod") * (-np.expm1(-2 * t / decay)))
    elif name == "steady":
        attack, decay, y = 0.004, 0, 1.35 * wave("keyboard")
    elif name == "chord":
        attack, decay = 0.026, 0
        y = 0.72 * wave("divider") + 0.87 * wave("chord")
    else:
        vintage = name == "harp27"
        attack = (0.0024 if vintage else 0.0036) * (1 + variation)
        decay = (0.56 if vintage else 0.51) * sus * (1 + variation)
        if vintage:
            y = wave("divider")
        elif name == "trem":
            y = wave("harp")
        else:
            y = wave("harp_base") + wave("harp_mod") * (0.21 + 0.38 * np.exp(-t / 0.085))
        # Gentle loss of upper partials as the contact discharges.
        y = signal.sosfilt(signal.butter(1, 4250, "low", fs=SR, output="sos"), y)
        # Partially load the already shaped waveform to avoid double filtering.
        softened = signal.sosfilt(
            signal.butter(1, POLE * (1 + variation), "low", fs=SR, output="sos"), y
        )
        blend = 0.68 if vintage else 0.28 + 0.38 * (-np.expm1(-t / 0.21))
        y = (1 - blend) * y + blend * softened
        y *= (1.19 if vintage else 1.78) * (33 / RESISTORS[position]) ** 0.38
        if name == "trem":
            y *= 0.55 + 0.45 * np.sin(TAU * 5.65 * clock)
    env = -np.expm1(-t / attack) * np.exp(-np.maximum(t - gate, 0) / release)
    if decay:
        env *= np.exp(-t / decay)
    env[-240:] *= np.linspace(1, 0, min(240, len(env)))
    return y * env * min(1.0, (810 / f) ** 0.46)


def peak(x, frequency, q, db):
    a = 10 ** (db / 40)
    w = TAU * frequency / SR
    alpha = np.sin(w) / (2 * q)
    b = -2 * np.cos(w)
    return signal.lfilter(
        [1 + alpha * a, b, 1 - alpha * a], [1 + alpha / a, b, 1 - alpha / a], x, axis=0
    )


def measured_input(y):
    """Cancel the modeled resonance on voices already measured through a line output."""
    return peak(y, RESONANCE, 1.1, -1.65)


def output_stage(x, speaker, ir=None):
    """Soft saturation at twice the mix rate followed by the selected monitor."""
    x = peak(x, RESONANCE, 1.1, 1.65)
    # Process channels separately to limit temporary memory on longer cues.
    for ch in range(x.shape[1]):
        up = signal.resample_poly(x[:, ch], 2, 1)
        x[:, ch] = signal.resample_poly(np.tanh(1.42 * up + 0.028) - np.tanh(0.028), 1, 2)
    if speaker:
        if ir is not None:
            return signal.oaconvolve(x, ir[:, None], axes=0)[: len(x)]
        x = signal.sosfilt(signal.butter(1, COUPLING, "high", fs=SR, output="sos"), x, axis=0)
        x = signal.sosfilt(signal.butter(2, [165, 5900], "band", fs=SR, output="sos"), x, axis=0)
        x = peak(peak(x, 325, 1.25, 3.1), 2350, 1.05, 2.8)
    return x


def read_ir(path):
    x, sr = sf.read(path, always_2d=True)
    if x.shape[1] != 1 or not 0 < len(x) <= sr * 2 or not np.isfinite(x).all() or not np.any(x):
        raise ValueError("Use a finite, non-silent mono impulse response of up to two seconds")
    ir = signal.resample_poly(x[:, 0], SR, sr)
    return ir / np.linalg.norm(ir)
