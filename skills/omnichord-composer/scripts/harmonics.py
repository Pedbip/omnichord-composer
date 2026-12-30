"""Compare isolated Omni-84 WAVs and local synthesis at two independent time windows."""

import argparse
import json
from pathlib import Path

import analog
import numpy as np
import omni
import soundfile as sf
from calibrate import LANES, OMNI84
from local_profile import cache_path, validate
from scipy import signal


def spectrum(data, rate, expected, count):
    # Estimate the fundamental independently in each frame with a parabolic peak fit.
    size = 1 << (len(data) * 8 - 1).bit_length()
    power = abs(np.fft.rfft((data - data.mean()) * np.hanning(len(data)), size))
    center = expected * size / rate
    width = max(2, round(center * 0.04))
    left = round(center) - width
    index = left + np.argmax(power[left : round(center) + width + 1])
    a, b, c = np.log(power[index - 1 : index + 2] + 1e-15)
    fundamental = index + 0.5 * (a - c) / (a - 2 * b + c)
    levels = []
    for h in range(1, count + 1):
        k = round(h * fundamental)
        radius = max(2, round(min(center * 0.25, k * 0.002)))
        levels.append(power[k - radius : k + radius + 1].max())
    return 20 * np.log10(np.maximum(levels, 1e-14) / levels[0]), fundamental * rate / size


def audit(folder, profile):
    rows = []
    for path in sorted(folder.rglob("*.wav")):
        match = OMNI84.fullmatch(path.name)
        if not match:
            continue
        layer, octave, pc = match.groups()
        voice = LANES[layer.lower()]
        n = omni.midi(pc.upper() + str(int(octave) + 2))
        ref, sr = sf.read(path, always_2d=True, frames=sf.info(path).samplerate)
        ref = ref[:, np.argmax(ref.std(axis=0))]
        freq = omni.freq(n)
        count = min(32, int(0.45 * min(sr, omni.SR) / freq))
        part = {"pulse": "main", "trem": "sub", "steady": "key", "bass": "bass"}[voice]
        synth = omni.tone(voice, n, 0.48, 1, 440, 0, profile, modern=True)
        level = omni.PARTS[part][1] * 0.75 * 10 ** (-6 / 20)
        line = signal.sosfilt(
            signal.butter(2, 27, "highpass", fs=omni.SR, output="sos"),
            analog.measured_input(synth) * level,
        )
        line = analog.output_stage(line[:, None], False)[:, 0]
        for name, lo, hi in (("attack", 0.005, 0.085), ("body", 0.18, 0.40)):
            target, hz = spectrum(ref[round(sr * lo) : round(sr * hi)], sr, freq, count)
            for stage, data in (("voice", synth), ("line", line)):
                test, output_hz = spectrum(
                    data[round(omni.SR * lo) : round(omni.SR * hi)], omni.SR, freq, count
                )
                diff = test[1:] - target[1:]
                errors = abs(diff[target[1:] >= -40])
                rows.append(
                    (voice, n, name, stage, 1200 * np.log2(output_hz / hz), errors.tolist())
                )
    if len({(row[0], row[1]) for row in rows}) != 171 or len(rows) != 171 * 4:
        raise ValueError("Select one complete extracted Omni-84 library")
    report = {}
    for voice in ("all", *LANES.values()):
        for name in ("attack", "body"):
            for stage in ("voice", "line"):
                selected = [
                    r for r in rows if (voice == "all" or r[0] == voice) and r[2:4] == (name, stage)
                ]
                errs = [e for row in selected for e in row[-1]]
                cents = [abs(row[-2]) for row in selected]
                report[f"{voice}/{name}/{stage}"] = {
                    "notes": len(selected),
                    "partials": len(errs),
                    "medianDb": round(float(np.median(errs)), 3),
                    "p95Db": round(float(np.percentile(errs, 95)), 3),
                    "medianCents": round(float(np.median(cents)), 3),
                }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("--profile", type=Path, default=cache_path())
    args = parser.parse_args()
    profile = validate(json.loads(args.profile.read_text(encoding="utf8")))
    print(json.dumps(audit(args.library, profile), indent=2))
