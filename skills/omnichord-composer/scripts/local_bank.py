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
    # Clave_2A also contains a strong kick. Rotating it here adds an unscored bass hit.
    37: ("Clave", "2G 2G#"),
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
    if not chord:
        # The 2.2.0 drum WAVs have about 2 ms of lead-in. Preserve 0.25 ms
        # before the 5% crossing and cap the trim to protect slow attacks.
        onset = int(np.argmax(abs(x) >= 0.05 * abs(x).max()))
        x = x[min(96, max(0, onset - 12)) :]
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
                # Use the same round-robin order for archives and extracted folders.
                files = {}
                for item in archive.infolist():
                    parts = PurePosixPath(item.filename).parts
                    if len(parts) < 3 or parts[-3] != "Samples" or "__MACOSX" in parts:
                        continue
                    name = "/".join(parts[-2:])
                    if name in paths and 0 < item.file_size <= 8 * 1024**2:
                        if name in files:
                            raise ValueError("Duplicate local recording")
                        files[name] = item
                for name in paths:
                    if name in files:
                        add(name, archive.read(files[name]))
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


# Prefer the user's isolated voices. Never load the two combined hits or a loop.
OMNIDRUMS = {
    36: ("Kick 1", "Kick 2"),
    37: ("Clave",),
    38: ("Snare 1", "Snare 2"),
    42: ("Hat 1", "Hat 2", "Hat 3"),
    49: ("Open Hat",),
}


def drum_archive():
    from pathlib import Path

    from local_profile import home

    candidates = (base / "Omnidrums.zip" for base in (home() / "inbox", Path.home() / "Downloads"))
    return next((f for f in candidates if f.is_file() and not f.is_symlink()), None)


def omnidrums(notes):
    source = drum_archive()
    if not source or not notes:
        return {}
    bank = {}
    try:
        with zipfile.ZipFile(source) as z:
            for n in sorted(notes & OMNIDRUMS.keys()):
                for name in OMNIDRUMS[n]:
                    info = z.getinfo(f"Omnidrums/One Shots/{name}.wav")
                    if not 0 < info.file_size < 1024**2:
                        raise ValueError("Unexpected hit size")
                    with sf.SoundFile(io.BytesIO(z.read(info))) as w:
                        if w.channels != 2 or w.samplerate != 44100 or not 512 < len(w) < 44100:
                            raise ValueError("Unexpected one-shot format")
                        x = w.read().mean(axis=1)
                    if not np.isfinite(x).all() or x.std() < 1e-5:
                        raise ValueError("Invalid one-shot")
                    y = signal.resample_poly(x - x.mean(), 160, 147)
                    y[:8] *= np.linspace(0, 1, 8)
                    y[-96:] *= np.linspace(1, 0, 96)
                    y *= np.linalg.norm(analog.percussion(n)) / np.linalg.norm(y)
                    bank.setdefault(n, []).append(y)
    except (KeyError, OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
        print(f"Omnidrums unavailable ({exc}). Using fallback kit.", file=sys.stderr)
        return {}
    if bank:
        print("Using local Omnidrums one-shots for", len(bank), "drum lanes.")
    return bank
