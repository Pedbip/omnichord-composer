"""Read only requested, authorized Dehli Musikk 2.2.0 hits and chord buttons in memory."""

import io
import sys
import zipfile
from pathlib import PurePosixPath

import analog
import numpy as np
import soundfile as sf
from scipy import signal

ROOTS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
QUALITIES = ["", "m", "7", "m7", "maj7", "dim", "aug"]
# The long hats supply the ride lane. The source has no separate ride recording.
HITS = {
    36: ("Kick", "1C 1C# 1D 1D# 1E 1F 1F#"),
    37: ("Clave", "2G 2G# 2A"),
    38: ("Snare", "1G 1G# 1A 1A# 1B 2C"),
    42: ("HiHat", "2C# 2D 2D# 2E"),
    49: ("HiHat", "2F 2F#"),
}


def read_wav(payload, chord):
    with sf.SoundFile(io.BytesIO(payload)) as wav:
        if (
            wav.samplerate != 48000
            or wav.channels not in (1, 2)
            or not 240 < len(wav) <= 12 * 48000
        ):
            raise ValueError("Unexpected sample format")
        x = wav.read(frames=9 * 48000 if chord else 48000, always_2d=True)
    x = x[:, np.argmax(x.std(axis=0))].copy()
    if not np.isfinite(x).all() or np.std(x) < 1e-5 or (chord and len(x) < 96000):
        raise ValueError("Invalid local recording")
    x -= x.mean()
    x[:12] *= np.linspace(0, 1, 12)
    x[-96:] *= np.linspace(1, 0, 96)
    return x


def load(source, buttons, drums):
    paths = {}
    for key in buttons:
        pc, kind = key.split(":")
        if kind in QUALITIES:
            paths[f"Chords/Chords_{QUALITIES.index(kind) + 1}{ROOTS[int(pc)]}.wav"] = key
    for n in sorted(drums & HITS.keys()):
        name, notes = HITS[n]
        for note in notes.split():
            paths[f"Drums/{name}_{note}.wav"] = n
    if not paths or not source:
        return {}
    bank = {}
    try:

        def add(name, content):
            key = paths[name]
            x = read_wav(content, isinstance(key, str))
            if isinstance(key, str):
                bank[key] = x / np.std(x[:24000])
            else:
                gain = np.linalg.norm(analog.percussion(key)) / np.linalg.norm(x)
                bank.setdefault(key, []).append(x * min(gain, 1.6 / abs(x).max()))

        if source.is_dir():
            for name in paths:
                f = source / "Samples" / name
                if f.is_file() and not f.is_symlink() and f.stat().st_size <= 8 * 1024**2:
                    add(name, f.read_bytes())
        else:
            with zipfile.ZipFile(source) as archive:
                for item in archive.infolist():
                    parts = PurePosixPath(item.filename).parts
                    if len(parts) < 3 or parts[-3] != "Samples" or "__MACOSX" in parts:
                        continue
                    name = "/".join(parts[-2:])
                    if name in paths and 0 < item.file_size <= 8 * 1024**2:
                        add(name, archive.read(item))
                        del paths[name]
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
        print(
            f"Local buttons or percussion unavailable ({exc}). Using bundled bank.", file=sys.stderr
        )
        return {}
    if bank:
        print(
            "Using local OM-84 recordings for",
            sum(isinstance(k, str) for k in bank),
            "chord buttons and",
            sum(len(v) for k, v in bank.items() if isinstance(k, int)),
            "drum hits.",
        )
    return bank


def button(data, gate, a4):
    length = round(48000 * (gate + 0.66))
    x = analog.extend(data, int(np.ceil(length * a4 / 440)) + 1)
    if a4 != 440:
        x = signal.resample_poly(x, 440, a4)
    t = np.arange(length) / 48000
    return x[:length] * np.exp(-np.maximum(t - gate, 0) / 0.083)
