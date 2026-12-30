"""Compare local, tightly trimmed OM-84 drum loops against the rendered drum bus."""

import argparse
import io
import json
import re
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

import numpy as np
import om84
import soundfile as sf
from scipy import signal


def identify(name):
    """Match names such as 'Rock 1 (127bpm).wav' or '98 BPM/Country.wav'."""
    lower = name.lower()
    tempos = set(re.findall(r"(?<![\d.])(\d{2,3}(?:\.\d+)?)[ _-]*bpm\b", lower.replace("_", " ")))
    clean = re.sub(r"[^a-z0-9]", "", lower)
    styles = [style for style in om84.PATTERNS if style in clean]
    if len(tempos) != 1 or len(styles) != 1:
        return None
    return styles[0], float(tempos.pop())


def sources(path):
    """Read matched WAVs in place. Never extract an archive or execute presets."""
    if path.is_file() and path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            for item in archive.infolist():
                name = PurePosixPath(item.filename)
                if (
                    name.suffix.lower() != ".wav"
                    or name.name.startswith(".")
                    or "__MACOSX" in name.parts
                ):
                    continue
                label = identify(str(name))
                if label:
                    if not 0 < item.file_size <= 64 * 1024**2:
                        raise ValueError("Loop exceeds the 64 MiB file limit")
                    yield (*label, io.BytesIO(archive.read(item)))
    else:
        if not path.exists():
            raise FileNotFoundError(path)
        for f in sorted(path.rglob("*")) if path.is_dir() else [path]:
            if f.suffix.lower() == ".wav" and f.is_file() and not f.name.startswith("."):
                label = identify(str(f.relative_to(path.parent if path.is_file() else path)))
                if label:
                    yield (*label, f)


def read_loop(source):
    with sf.SoundFile(source) as wav:
        if (
            wav.channels not in (1, 2)
            or not 16000 <= wav.samplerate <= 192000
            or not 0.5 <= len(wav) / wav.samplerate <= 60
        ):
            raise ValueError("Use a 0.5–60 second mono or stereo WAV at 16–192 kHz")
        y = wav.read(always_2d=True)
        x = y[:, np.argmax(y.std(axis=0))]
        if not np.isfinite(x).all() or np.std(x) < 1e-6:
            raise ValueError("Silent or invalid reference")
        return x - x.mean(), wav.samplerate


def drum_score(style, bpm, cycles, stock):
    return {
        "model": "om84",
        "mode": "manual",
        "sync": False,
        "rhythmBank": "om84",
        "rhythm": style,
        "bpm": bpm,
        "meter": "6/8" if style in ("swing", "blues") else 3 if style == "waltz" else 4,
        "bars": [{} for _ in range(cycles * 2)],
        "output": "line",
        "tail": 0,
        "fade": 0.005,
        "calibration": "stock" if stock else "auto",
    }


def attacks(x, sr, cells):
    """Locate the strongest increase in 4 ms RMS around each downbeat-aligned grid cell."""
    n = len(x)
    step = n / cells
    width = round(0.004 * sr)
    # A decaying 80 Hz kick still oscillates inside a 4 ms window. Suppress
    # this ripple for edge detection and inspect bass energy separately.
    x = signal.sosfilt(signal.butter(2, 180, fs=sr, btype="highpass", output="sos"), x)
    padded = np.pad(x, (width * 4, width * 4))
    power = np.cumsum(np.r_[0.0, padded**2])
    rms = np.sqrt(np.maximum(0, (power[width:] - power[:-width]) / width))
    rise = np.maximum(0, rms[3 * width : 3 * width + n] - rms[width : width + n])
    radius = round(0.32 * step)
    peaks, offsets = [], []
    for k in range(cells):
        center = round(k * step)
        left = max(0, center - radius)
        hit = left + np.argmax(rise[left : center + radius])
        peaks.append(rise[hit])
        offsets.append((hit - center) * 1000 / sr)
    threshold = max(np.max(peaks) * 0.065, np.median(rise) * 8)
    return np.array(peaks) > threshold, np.array(offsets)


def low_attacks(x, sr, cells):
    """Flag new low-frequency bursts even when a simultaneous hat masks an extra kick."""
    low = signal.sosfilt(signal.butter(4, 150, fs=sr, btype="lowpass", output="sos"), x)
    step = len(x) / cells
    width = min(round(0.034 * sr), round(0.55 * step))
    # Allow for the early edge of a tape hit when measuring the pre-hit floor.
    guard = min(round(0.014 * sr), round(0.2 * step))
    envelope = np.pad(low, (width + guard, 0))
    energy = np.cumsum(np.r_[0.0, envelope**2])
    starts = np.rint(np.arange(cells) * step).astype(int) + width + guard
    before = np.sqrt(np.maximum(0, energy[starts - guard] - energy[starts - guard - width]))
    after = np.sqrt(np.maximum(0, energy[starts + width] - energy[starts]))
    return after > np.maximum(before * 1.6, 0.25 * after.max())


def compare(ref, sr, rendered, rate, style, cycles):
    size = len(om84.PATTERNS[style]["kick"])
    a, ta = attacks(ref, sr, cycles * size)
    b, tb = attacks(rendered, rate, cycles * size)
    low_a = low_attacks(ref, sr, cycles * size)
    low_b = low_attacks(rendered, rate, cycles * size)
    shared = a & b
    a, b = a | low_a, b | low_b
    delta = ta[shared] - tb[shared]

    def indices(mask):
        return np.flatnonzero(mask).tolist()

    return {
        "cycles": cycles,
        "cellsPerCycle": size,
        "referenceOnly": indices(a & ~b),
        "renderOnly": indices(b & ~a),
        "referenceOnlyLow": indices(low_a & ~low_b),
        "renderOnlyLow": indices(low_b & ~low_a),
        "sharedAttacks": int(shared.sum()),
        "offsetsOver5ms": indices(shared & (abs(ta - tb) > 5)),
        "medianOffsetMs": round(float(np.median(delta)), 3) if len(delta) else None,
        "p95AbsOffsetMs": round(float(np.percentile(abs(delta), 95)), 3) if len(delta) else None,
    }


def lane_check(x, sr, style, cycles):
    """Omnidrums-specific diagnostic. Boundaries assume a tightly cut, unprocessed loop."""
    size = len(om84.PATTERNS[style]["kick"])
    cells = cycles * size
    edges = np.rint(np.arange(cells) * len(x) / cells).astype(int)

    def rms(low, high, milliseconds):
        y = signal.sosfilt(signal.butter(4, [low, high], fs=sr, btype="band", output="sos"), x)
        energy = np.cumsum(np.r_[0.0, y * y])
        ends = np.minimum(edges + round(sr * milliseconds / 1000), len(x))
        power = (energy[ends] - energy[edges]) / (ends - edges)
        return np.median(np.sqrt(np.maximum(0, power)).reshape(cycles, size), axis=0)

    levels = {"kick": rms(45, 145, 47), "snare": rms(208, 355, 46), "click": rms(1730, 2300, 23)}
    peak = levels["kick"].max()
    result = {}
    for lane, threshold in (("kick", -12), ("snare", -19), ("click", -20)):
        measured = levels[lane] > peak * 10 ** (threshold / 20)
        scheduled = np.array(list(om84.PATTERNS[style][lane])) == "x"
        result[lane] = {
            "referenceOnly": np.flatnonzero(measured & ~scheduled).tolist(),
            "gridOnly": np.flatnonzero(scheduled & ~measured).tolist(),
        }
    return result


def cymbal_levels(x, sr, cells):
    """Measure windows from each detected edge, relative to the median strong kick."""
    found, offset = attacks(x, sr, cells)
    edges = np.rint(
        np.arange(cells) * len(x) / cells + np.where(found, offset - 4, 0) * sr / 1000
    ).astype(int)

    def energy(lo, hi, windows):
        y = signal.sosfilt(signal.butter(4, [lo, hi], fs=sr, btype="band", output="sos"), x)
        total = np.cumsum(np.r_[0.0, y * y])
        for a, b in windows:
            left = np.clip(edges + round(sr * a / 1000), 0, len(x))
            right = np.clip(edges + round(sr * b / 1000), 0, len(x))
            yield np.sqrt(np.maximum(0, total[right] - total[left]) / np.maximum(1, right - left))

    low = next(energy(45, 145, [(0, 50)]))
    scale = max(1e-12, np.median(low[low > 0.65 * low.max()])) if low.max() > 0 else 1
    values = list(energy(7000, 16500, [(0, 8), (8, 18), (18, 32), (32, 50), (50, 72)]))
    for lo, hi in [(4000, 8000), (8500, 11500), (11500, 14000), (14000, 17000)]:
        values.extend(energy(lo, hi, [(0, 40)]))
    return 20 * np.log10(np.maximum(1e-7, np.stack(values, axis=1) / scale))


def cymbal_error(ref, sr, rendered, rate, style, cycles):
    grid = om84.PATTERNS[style]
    select = np.tile([a == "x" or b == "x" for a, b in zip(grid["hat"], grid["ride"])], cycles)
    a = cymbal_levels(ref, sr, len(select))[select]
    b = cymbal_levels(rendered, rate, len(select))[select]
    return np.column_stack(
        (np.maximum(-60, a[:, :5]) - np.maximum(-60, b[:, :5]), a[:, 5:] - b[:, 5:])
    )


def cymbal_summary(rows):
    return {
        "positions": len(rows),
        "medianBandErrorDb": round(float(np.median(abs(rows[:, 5:]))), 3),
        "envelopeRmseDb": round(float(np.sqrt(np.mean(rows[:, :5] ** 2))), 3),
    }


def audit(path, out, stock=False, check_lanes=False, tape=False):
    import omni

    if tape and stock:
        raise ValueError("Choose either local tape timing or stock playback")
    if out.exists():
        raise FileExistsError(out)
    rows = []
    errors = []
    with tempfile.TemporaryDirectory() as folder:
        for style, bpm, source in sources(path):
            if not 20 <= bpm <= 300:
                raise ValueError("Use BPM labels from 20 to 300")
            x, sr = read_loop(source)
            beats = len(om84.PATTERNS[style]["kick"]) / 4
            ratio = len(x) / sr * bpm / 60 / beats
            cycles = round(ratio)
            if not cycles or abs(ratio - cycles) > min(0.03 * cycles, 0.15):
                raise ValueError(
                    f"{style} {bpm:g} BPM needs whole {beats}-beat cycles. Check trimming and tempo."
                )
            effective = 60 * beats * cycles * sr / len(x)
            prefix = Path(folder) / "drums"
            score = drum_score(style, bpm, cycles, stock)
            score["rhythmTiming"] = "tape" if tape else "grid"
            omni.render(score, prefix)
            y, rate = read_loop(prefix.with_suffix(".wav"))
            result = compare(x, sr, y, rate, style, cycles)
            if check_lanes and sr > 34000:
                differences = cymbal_error(x, sr, y, rate, style, cycles)
                errors.append(differences)
                result["cymbals"] = cymbal_summary(differences)
            if check_lanes:
                result["referenceVsGrid"] = lane_check(x, sr, style, cycles)
            rows.append(
                {
                    "style": style,
                    "bpm": bpm,
                    "estimatedBpm": round(effective, 4),
                    **result,
                }
            )
    if not rows:
        raise ValueError(
            "No references found. Use a style and BPM in each filename, e.g. Rock 1 (127bpm).wav"
        )
    missing = sorted(set(om84.PATTERNS) - {r["style"] for r in rows})
    out.parent.mkdir(exist_ok=True, parents=True)
    with out.open("x", encoding="utf8") as f:
        json.dump(
            {
                "calibration": "stock" if stock else "auto",
                "rhythmTiming": "tape" if tape else "grid",
                "missingStyles": missing,
                "cymbals": cymbal_summary(np.concatenate(errors)) if errors else None,
                "loops": rows,
            },
            f,
            indent=2,
        )
        f.write("\n")
    print(f"Compared {len(rows)} loops, {len(missing)} styles missing. Results in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source", type=Path, help="Local WAV, folder or ZIP of authorized drum loops"
    )
    parser.add_argument("--out", type=Path, required=True, help="New private JSON report")
    parser.add_argument("--stock", action="store_true")
    parser.add_argument(
        "--omnidrums",
        action="store_true",
        help="Check the low, snare and clave bands against the grid for the Omnidrums pack",
    )
    parser.add_argument(
        "--tape",
        action="store_true",
        help="Render with the timing of the locally installed Omnidrums archive",
    )
    args = parser.parse_args()
    audit(args.source, args.out, args.stock, args.omnidrums, args.tape)
