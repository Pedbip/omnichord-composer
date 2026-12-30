"""Rebuild the CC0 bank from local source files described in references/fidelity.md."""

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

ROOTS = [1, 8, 3, 10, 5, 0, 7, 2, 9, 4, 11, 6]
KINDS = {
    "": (4, 7),
    "dim": (3, 9),
    "aug": (4, 8),
    "7": (4, 10),
    "m7": (3, 10),
    "m": (3, 7),
    "maj7": (4, 11),
}
RATE = 24000


def cut(path, intervals):
    x, sr = sf.read(path, always_2d=True)
    x = x.mean(axis=1)
    assert sr == 44100
    rms = np.sqrt((x[: len(x) // 441 * 441].reshape(-1, 441) ** 2).mean(1))
    active = np.flatnonzero(rms > rms.max() * 0.1)
    groups = np.split(active, np.where(np.diff(active) > 3)[0] + 1)
    for pc, group in zip(ROOTS, groups, strict=True):
        start = max(0, int(group[0]) * 441 - 220)
        assert group[-1] * 441 - start > 4.2 * sr
        y = x[start : start + round(sr * 4.2)].copy()
        spec = abs(np.fft.rfft(y * np.hanning(len(y)), sr * 8))
        k = np.argmax(spec)
        shift = np.polyfit([-1, 0, 1], np.log(spec[k - 1 : k + 2]), 2)
        hz = (k - shift[1] / (2 * shift[0])) / 8
        note = 42 + (pc - 6) % 12
        cents = 1200 * np.log2(hz / 440) - 100 * (note - 69)
        assert abs(cents) < 35, (path, pc, hz)
        # Check both color tones in the register used by the recording.
        for step in intervals:
            m = 54 + (pc + step - 6) % 12
            j = round(8 * hz * 2 ** ((m - note) / 12))
            assert spec[j - 9 : j + 10].max() > 0.025 * spec.max(), (path, pc, m)
        # Keep some of the recorded bass while making room for the independent bass lane.
        y = 0.23 * y + 0.77 * signal.filtfilt(*signal.iirnotch(hz, 14, sr), y)
        y[:150] *= np.linspace(0, 1, 150)
        y[-900:] *= np.linspace(1, 0, 900)
        y = signal.resample(y, round(4.2 * RATE * 2 ** (cents / 1200)))[: 4 * RATE]
        y *= 0.12 / np.std(y)
        y[-240:] *= np.linspace(1, 0, 240)
        assert abs(y).max() < 1, (path, pc, abs(y).max())
        yield pc, y, {"startFrame": start, "rootHz": round(hz, 4), "cents": round(cents, 2)}


def build(folder, out):
    out.mkdir(parents=True, exist_ok=True)
    clips, index = [], {}
    for number, (quality, steps) in enumerate(KINDS.items(), 173526):
        for pc, y, info in cut(folder / f"{number}.mp3", steps):
            index[f"{pc}:{quality}"] = dict(source=number, frame=len(clips) * 4 * RATE, **info)
            clips.append(y)
    sf.write(out / "buttons.flac", np.concatenate(clips), RATE, subtype="PCM_16")
    (out / "buttons.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    for name in (
        "bass_base",
        "bass_mod",
        "harp",
        "harp_base",
        "harp_mod",
        "keyboard",
        "chord",
        "drum_bd",
        "drum_snare",
        "drum_click",
        "drum_hihat",
        "drum_ride",
    ):
        data = np.fromfile(folder / f"{name}.raw", "<f4")
        assert np.isfinite(data).all() and abs(data).max() <= 1
        if name.startswith("drum"):
            sf.write(out / f"{name}.flac", data, 44100, subtype="PCM_16")
        else:
            assert len(data) == 100
            (out / f"{name}.raw").write_bytes(data.tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.source, args.out)
