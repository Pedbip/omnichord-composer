"""Optional private timing deviations. Never copy a drum loop into the mix."""

import io
import zipfile
from functools import lru_cache
from pathlib import PurePosixPath

import numpy as np
from compare_rhythms import attacks, identify, read_loop
from om84 import PATTERNS


@lru_cache(maxsize=64)
def offsets(path, stamp, name, bpm, size):
    with zipfile.ZipFile(path) as z:
        item = z.getinfo(name)
        if not 0 < item.file_size <= 64 * 1024**2:
            raise ValueError("Unexpected drum loop size")
        x, sr = read_loop(io.BytesIO(z.read(item)))
    count = round(len(x) / sr * bpm / 60 * 4)
    if not count or count % size:
        raise ValueError("Expected full rhythm cycles")
    found, peaks = attacks(x, sr, count)
    # A short rise detector peaks a few milliseconds into the transient.
    # Use only close matches and bound shifts to avoid crossing subdivisions.
    delta = np.where(found, peaks - 4.0, 0.0)
    return np.clip(delta, -20, 20) / 1000


class TapeTiming:
    def __init__(self, path, required=True):
        self.required = required
        self.unusable = set()
        if not path:
            raise ValueError("Tape timing needs Omnidrums.zip in Downloads or the private inbox")
        self.path = path
        self.stamp = path.stat().st_mtime_ns
        self.index = {}
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                f = PurePosixPath(name)
                if f.parts[:2] != ("Omnidrums", "Loops") or f.suffix.lower() != ".wav":
                    continue
                label = identify(name)
                if label:
                    style, bpm = label
                    self.index.setdefault(style, {})[bpm] = name

    def offset(self, style, beat, bpm):
        if style not in self.index:
            if not self.required:
                return None
            raise ValueError(f"Missing {style} in Omnidrums.zip")
        choices = self.index[style]
        rate = min(choices, key=lambda n: abs(n - bpm))
        name = choices[rate]
        if name in self.unusable:
            return None
        try:
            values = offsets(self.path, self.stamp, name, rate, len(PATTERNS[style]["kick"]))
        except (OSError, KeyError, ValueError, RuntimeError, zipfile.BadZipFile):
            if self.required:
                raise
            self.unusable.add(name)
            return None
        return float(values[round(beat * 4) % len(values)])


def select_tape(path, required=False):
    if not path and not required:
        return None
    try:
        return TapeTiming(path, required)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile):
        if required:
            raise
        return None
