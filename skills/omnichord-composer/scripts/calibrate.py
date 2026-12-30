"""Offline measurement of individual dry notes. Use mono or stereo WAV, one voice per file."""

import argparse
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal


def measure(path, n, a4, *, minimum_ms=650, separate_body=False):
    y, sr = sf.read(path, dtype="float64", always_2d=True)
    x = y[:, np.argmax(np.std(y, axis=0))]
    if len(x) < sr * minimum_ms / 1000 or not np.isfinite(x).all() or max(abs(x)) < 0.001:
        raise ValueError(
            f"{path}: supply at least {minimum_ms} ms of an isolated note without extended silence"
        )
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
    if not 0 < f < 0.45 * sr:
        raise ValueError(f"{path}: sample rate too low for the requested note")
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

    # Phase relative to the fundamental makes cuts at different cycles comparable.
    def snapshot(seconds):
        window = x[: round(seconds * sr)]
        fft = np.fft.rfft(window * np.hanning(len(window)), sr * 4)
        bins = np.arange(1, len(weights) + 1)
        partials = fft[np.rint(4 * measured * bins).astype(int)]
        return (abs(partials) / max(1e-10, abs(partials[0]))).clip(0, 4), np.angle(
            partials
        ) - bins * np.angle(partials[0])

    early, _ = snapshot(max(0.075, 6 / measured))
    _, phases = snapshot(0.45)
    if separate_body:
        # Tremolo creates sidebands and the bass changes shape during its decay.
        # Locate the local fundamental before measuring each partial. Avoid a
        # wide search for upper harmonics crossing into the next harmonic.
        def partials(start, stop):
            data = x[round(sr * start) : round(sr * stop)]
            bins = abs(np.fft.rfft(data * np.hanning(len(data)), 4 * sr))
            centre = round(4 * measured)
            radius = max(12, round(0.01 * centre))
            lo = centre - radius
            base = lo + np.argmax(bins[lo : centre + radius + 1])
            result = []
            for k in range(1, len(weights) + 1):
                delta = min(round(0.24 * base), max(12, round(base * k * 0.003)))
                result.append(bins[k * base - delta : k * base + delta + 1].max())
            return np.clip(np.asarray(result) / max(1e-10, result[0]), 0, 4)

        early = partials(0, max(0.09, 6 / measured))
        weights = partials(0.155, 0.425).tolist()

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
        "attackWeights": early.tolist(),
        "phases": phases.tolist(),
    }
    if len(x) >= sr:
        a = env[valid][:: max(1, sr // 200)]
        if len(a) > 155:
            z = signal.detrend(np.log(a))
            powers = abs(np.fft.rfft(z * np.hanning(len(z)), 2000))
            k = 30 + int(np.argmax(powers[30:91]))
            if powers[k] > len(z) * 0.025:
                p.update(
                    rate=k * sr / (max(1, sr // 200) * 2000),
                    depth=min(0.48, np.std(z) * 0.84),
                )
    return p


def interpolate(choices, n):
    """Blend adjacent measurements by semitone, wrapping phase along the short arc."""
    rows = sorted(choices, key=lambda q: q["note"])
    lo = max((q for q in rows if q["note"] <= n), key=lambda q: q["note"], default=rows[0])
    hi = min((q for q in rows if q["note"] >= n), key=lambda q: q["note"], default=rows[-1])
    if lo["note"] == hi["note"]:
        return lo
    u = (n - lo["note"]) / (hi["note"] - lo["note"])
    out = {}
    if lo.get("separateBody") and hi.get("separateBody"):
        out["separateBody"] = True
    for key in ("attack", "decay", "rate", "depth"):
        if key in lo or key in hi:
            default = 5.65 if key == "rate" else 0
            out[key] = (1 - u) * lo.get(key, default) + u * hi.get(key, default)
    length = min(len(lo["weights"]), len(hi["weights"]))
    for key in ("weights", "attackWeights", "phases"):
        if key not in lo or key not in hi:
            continue
        left, right = (np.array(row[key][:length]) for row in (lo, hi))
        if key == "phases":
            out[key] = left + u * np.angle(np.exp(1j * (right - left)))
        else:
            out[key] = np.maximum(left, 1e-8) ** (1 - u) * np.maximum(right, 1e-8) ** u
    return out


# File labels in the DecentSampler release use C3 for MIDI 60. The key
# triggering a sample need not be the octave that sounds in the recording.
OMNI84 = re.compile(r"(SonicStrings[12]|Bass|Keyboard)_([0-9])([A-G]#?)\.wav", re.IGNORECASE)
LANES = {"sonicstrings1": "trem", "sonicstrings2": "pulse", "bass": "bass", "keyboard": "steady"}


def scan_omni84(folder, a4=440):
    """Measure local individual WAVs only. Never unpack a plugin or copy audio."""
    result = {}
    seen = set()
    skipped = []
    for path in sorted(folder.rglob("*")):
        match = OMNI84.fullmatch(path.name)
        if not match or not path.is_file():
            continue
        layer, octave, pc = match.groups()
        lane = LANES[layer.lower()]
        nominal = (
            24
            + 12 * int(octave)
            + ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"].index(pc.upper())
        )
        try:
            audio, sr = sf.read(path, frames=sf.info(path).samplerate, always_2d=True)
            # Omni-84 2.2.0 bass one-shots last 559 ms. The spectral window uses 450 ms.
            minimum_ms = 500 if lane == "bass" else 650
            if len(audio) < minimum_ms * sr / 1000 or not np.isfinite(audio).all():
                raise ValueError("short or invalid audio")
            y = audio[:, np.argmax(audio.std(axis=0))]
            power = abs(np.fft.rfft((y - y.mean()) * np.hanning(len(y)), sr * 2))

            def strength(n, power=power):
                f = 2 * a4 * 2 ** ((n - 69) / 12)
                lo, hi = round(0.96 * f), round(1.04 * f) + 1
                return power[lo:hi].max(initial=0)

            choices = [n for n in (nominal, nominal - 12, nominal + 12) if 24 <= n <= 113]
            note = max(choices, key=strength)
            row = measure(path, note, a4, minimum_ms=minimum_ms, separate_body=True)
            row["separateBody"] = True
        except (ValueError, sf.LibsndfileError) as exc:
            skipped.append((path.name, str(exc)))
            continue
        if (lane, note) in seen:
            raise ValueError(
                f"Duplicate {lane} note {note}. Select one library folder and check tuning."
            )
        row["triggerNote"] = nominal
        seen.add((lane, note))
        result.setdefault(lane, []).append(row)
    for name, reason in skipped:
        print(f"Skipped {name} ({reason})")
    if not result:
        raise ValueError(
            "No measurable Omni-84 WAVs. Use a local DecentSampler Samples folder, not a plugin bundle."
        )
    for name, rows in result.items():
        rows.sort(key=lambda row: row["note"])
        print(f"{name} | {len(rows)} measured | MIDI {rows[0]['note']} to {rows[-1]['note']}")
    return result


def scan(folder, a4):
    result = {}
    for path in sorted(folder.glob("*.wav")):
        name, n = path.stem.rsplit("_", 1)
        if not 24 <= int(n) <= 108:
            raise ValueError(path)
        result.setdefault(name, []).append(measure(path, int(n), a4))
    if not result:
        raise ValueError("Use filenames such as pulse_69.wav and trem_69.wav.")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--a4", type=int, default=440, choices=range(434, 447))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument(
        "--omni84", action="store_true", help="Read authorized local Omni-84 DecentSampler WAVs"
    )
    a = ap.parse_args()
    result = scan_omni84(a.folder, a.a4) if a.omni84 else scan(a.folder, a.a4)
    a.out.parent.mkdir(exist_ok=True, parents=True)
    a.out.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf8")
