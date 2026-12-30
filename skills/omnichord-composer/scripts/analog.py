"""Native output path and optional cabinet impulse response."""

import math

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
TAU = 2 * np.pi
RESONANCE = 1 / (TAU * math.sqrt(0.047 * 0.22e-6))
COUPLING = 1 / (TAU * 8 * 470e-6)


def peak(x, frequency, q, db):
    a = 10 ** (db / 40)
    w = TAU * frequency / SR
    alpha = np.sin(w) / (2 * q)
    b = -2 * np.cos(w)
    return signal.lfilter(
        [1 + alpha * a, b, 1 - alpha * a], [1 + alpha / a, b, 1 - alpha / a], x, axis=0
    )


def measured_input(y):
    """Cancel the modeled resonance on voices modeled at line output."""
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
