"""Offline measurement of individual dry notes. Use mono or stereo WAV, one voice per file."""

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal


def measure(path, n, a4):
    y, sr = sf.read(path, dtype="float64", always_2d=True)
    x = y[:, np.argmax(np.std(y, axis=0))]
    if len(x) < sr * 0.65 or not np.isfinite(x).all() or max(abs(x)) < 0.001:
        raise ValueError(f"{path}: supply at least 650 ms of an isolated note without extended silence")
    x = x - np.mean(x)
    env = np.sqrt(
        np.maximum(0, signal.fftconvolve(x * x, np.ones(sr // 100) / (sr // 100), "same"))
    )
    onset = np.flatnonzero(env > 0.06 * env.max())[0]
    x = x[onset:]
    env = env[onset:] / env.max()
    if len(x) < sr * 0.5:
        raise ValueError(f"{path}: recording is too short after the attack")
    f = a4 * 2 ** ((n - 69) / 12)
    seg = x[: round(0.45 * sr)]
    spec = abs(np.fft.rfft(seg * np.hanning(len(seg)), sr * 4))
    zone = np.arange(round(4 * f * 0.96), round(4 * f * 1.04) + 1)
    measured = zone[np.argmax(spec[zone])] / 4
    if spec[zone].max() < spec.max() * 0.07:
        raise ValueError(f"{path}: the fundamental does not match the specified note")

    def peak(k):
        centre = round(4 * k * measured)
        width = max(8, round(0.006 * centre))
        return max(spec[centre - width : centre + width + 1])

    weights = [peak(k) / peak(1) for k in range(1, min(33, int(0.45 * sr / measured) + 1))]
    t = np.arange(len(env)) / sr
    attack = np.flatnonzero(env >= 0.8)[0] / sr / 1.61
    valid = (t > 0.09) & (t < 1.3) & (env > 0.09)
    slope = np.polyfit(t[valid], np.log(env[valid]), 1)[0] if valid.sum() > 20 else -4.0
    decay = min(6.0, -1 / slope) if slope < -0.28 else 0.0
    p = {
        "note": n,
        "measuredHz": round(measured, 3),
        "attack": max(0.001, min(0.25, attack)),
        "decay": decay,
        "weights": weights,
    }
    if len(x) >= sr:
        a = env[valid][:: max(1, sr // 200)]
        if len(a) > 155:
            z = signal.detrend(np.log(a))
            powers = abs(np.fft.rfft(z * np.hanning(len(z)), 2000))
            k = 30 + int(np.argmax(powers[30:91]))
            if powers[k] > len(z) * 0.025:
                p.update(
                    rate=k * sr / (max(1, sr // 200) * 2000), depth=min(0.48, np.std(z) * 0.84)
                )
    return p


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--a4", type=int, default=440, choices=range(434, 447))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    result = {}
    for path in sorted(a.folder.glob("*.wav")):
        name, n = path.stem.rsplit("_", 1)
        if not 24 <= int(n) <= 108:
            raise ValueError(path)
        result.setdefault(name, []).append(measure(path, int(n), a.a4))
    if not result:
        raise ValueError("Use filenames such as pulse_69.wav and trem_69.wav.")
    a.out.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf8")
