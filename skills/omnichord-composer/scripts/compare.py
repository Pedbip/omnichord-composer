"""Render one cue through three paths, check MIDI parity and match loudness for listening."""

import argparse
import json
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from local_profile import default_profile
from omni import SR, render
from scipy.signal import resample_poly


def match(clips, target=-20):
    meter = pyln.Meter(SR)
    levels = [meter.integrated_loudness(x) for x in clips]
    if not np.isfinite(levels).all():
        raise ValueError("Select a passage with audible events in every version.")
    peaks = [20 * np.log10(abs(resample_poly(x, 4, 1)).max()) for x in clips]
    common = min(target, min(l - p - 2 for l, p in zip(levels, peaks)))
    return [x * 10 ** ((common - l) / 20) for x, l in zip(clips, levels)]


def save(path, x):
    sf.write(path.with_suffix(".wav"), x, SR, subtype="PCM_24")
    sf.write(path.with_suffix(".mp3"), x, SR, compression_level=0.15)
    y, _ = sf.read(path.with_suffix(".mp3"))
    print(
        f"{path.name} MP3 | {pyln.Meter(SR).integrated_loudness(y):.2f} LUFS | "
        f"{20 * np.log10(abs(resample_poly(y, 4, 1)).max()):.2f} dBTP (4x estimate)"
    )


def compare(score, out, seconds, drive_check=False):
    if "stylophone" in score:
        raise ValueError(
            "Use a solo Omnichord score for engine comparisons. Render duets with omni.py."
        )
    if not np.isfinite(seconds) or seconds < 1:
        raise ValueError("Use an excerpt of at least one second")
    out.mkdir(exist_ok=True, parents=True)
    paths = []
    if drive_check:
        profile = default_profile()
        if not profile:
            raise ValueError("Install the Omni-84 DecentSampler profile before --drive-check")
        variants = [
            ("prior", {"engine": "v3", "output": "line", "profile": profile, "profileDriveDb": 0}),
            ("clean", {"engine": "v3", "output": "line", "profile": profile, "profileDriveDb": -6}),
        ]
    else:
        variants = [
            (f"{engine}-{output}", {"engine": engine, "output": output, "calibration": "stock"})
            for engine, output in (("v2", "line"), ("v3", "line"), ("v3", "speaker"))
        ]
    for label, options in variants:
        path = out / label
        render({**score, **options}, path)
        paths.append(path)
    if len({p.with_suffix(".mid").read_bytes() for p in paths}) != 1:
        raise RuntimeError("MIDI differs between renders")
    clips = match([sf.read(p.with_suffix(".wav"))[0] for p in paths])
    for path, clip in zip(paths, clips):
        save(path, clip)
    a, b = [x[: round(seconds * SR)].copy() for x in clips[:2]]
    for x in (a, b):
        x[-SR // 4 :] *= np.cos(np.linspace(0, np.pi / 2, SR // 4)) ** 2
    a, b = match([a, b])
    save(
        out / ("prior-then-clean" if drive_check else "v2-then-v3"), np.r_[a, np.zeros(SR // 2), b]
    )
    print(f"Same MIDI. Second excerpt starts at {len(a) / SR + 0.5:.3f} s.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--seconds", type=float, default=11.5)
    parser.add_argument(
        "--drive-check",
        action="store_true",
        help="Compare calibrated line renders at original and reduced drive",
    )
    args = parser.parse_args()
    compare(
        json.loads(args.score.read_text(encoding="utf-8-sig")),
        args.out,
        args.seconds,
        args.drive_check,
    )
