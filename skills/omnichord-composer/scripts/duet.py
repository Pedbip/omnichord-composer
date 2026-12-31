"""Offline score exchange, synchronized audio and MIDI for the two Composer skills."""

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import mido
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from tempo import meter_beats

SR = 48000
PPQ = 960
SYNTHS = {"cross", "pad", "sub", "arp", "pluck", "saw", "blip"}
PITCHES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def follow(track, events, count, meter):
    """Translate model-specific contact order and actual played notes to explicit pitches."""
    source = track.pop("follow")
    shift = track.pop("shift", 0)
    if "bars" in track or track.get("voice") not in SYNTHS:
        raise ValueError("Use follow on a synth track without bars")
    if type(shift) is not int or not -48 <= shift <= 48:
        raise ValueError("shift must be an integer within ±48 semitones")
    if source in ("chords", "root"):
        rows = [
            (at, gate, notes if source == "chords" else [33 + (notes[0] - 33) % 12], v)
            for at, gate, notes, v in events.harmony
        ]
    elif source in ("plate", "bass"):
        lane = "main" if source == "plate" else "bass"
        rows = [
            (events.tempo.beats(at), events.tempo.beats(at + gate) - events.tempo.beats(at), [n], v)
            for part, at, n, gate, v, *_ in events
            if part == lane
        ]
    else:
        raise ValueError("Choose follow chords, root, plate or bass")
    bars = [[] for _ in range(count)]
    # Shorten a previous contact on retrigger, since synth voices cannot overlap themselves.
    previous = {}
    for at, gate, notes, v in rows:
        start = round(at * PPQ)
        end = min(round((at + gate) * PPQ), count * meter * PPQ)
        if end <= start or v <= 0:
            continue
        pitches = []
        for note in notes:
            n = note + shift
            if not 24 <= n <= 96:
                raise ValueError(
                    f"Followed MIDI note {n} outside C1–C7. Adjust shift in semitones."
                )
            pitches.append(PITCHES[n % 12] + str(n // 12 - 1))
        bar, tick = divmod(start, meter * PPQ)
        if len(pitches) == 1:
            pitch = pitches[0]
            if pitch in previous:
                old, old_start = previous[pitch]
                if old_start == start:
                    old[2] = max(old[2], (end - start) / PPQ)
                    old[3] = max(old[3], min(1.0, v))
                    continue
                old[2] = min(old[2], (start - old_start) / PPQ)
        event = [
            tick / PPQ,
            pitches if len(pitches) > 1 else pitches[0],
            (end - start) / PPQ,
            max(0.001, min(1.0, v)),
        ]
        bars[bar].append(event)
        if len(pitches) == 1:
            previous[pitches[0]] = event, start
    track["bars"] = bars


def expand(score, events, duration):
    """Return a plain Stylophone Composer score with no custom fields."""
    block = score["stylophone"]
    if not isinstance(block, dict):
        raise TypeError("stylophone must be an object")
    data = dict(block)
    meter = meter_beats(score)
    bpm = score.get("bpm", 90)
    count = len(score["bars"])
    grid = {
        "meter": meter,
        "bpm": bpm,
        "a4": score.get("a4", 440),
        "seconds": duration,
        "tail": score.get("tail", 2.4),
    }
    for key, value in grid.items():
        if key in data and data[key] != value:
            raise ValueError(f"Conflicting {key}. Set it once on the Omnichord score.")
    data.update(grid)
    data.setdefault("seed", score.get("seed", 84))
    if "tracks" in data:
        tracks = [dict(t) for t in data["tracks"]]
        data["tracks"] = tracks
    else:
        tracks = [data]
    for item in tracks:
        if "follow" in item:
            follow(item, events, count, meter)
        if not isinstance(item.get("bars"), list) or len(item["bars"]) > count:
            raise ValueError("Each Stylophone track must fit the Omnichord bar count")
    return data


def locate(folder):
    """Only trusted install locations or an explicit CLI path may select executable code."""
    if folder:
        roots = [Path(folder).expanduser()]
    else:
        here = Path(__file__).resolve().parents[1]
        roots = [
            here.parent / "stylophone-composer",
            Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
            / "skills/stylophone-composer",
            Path.home() / ".claude/skills/stylophone-composer",
        ]
    for root in roots:
        for sub in ("", "skills/stylophone-composer"):
            path = root / sub / "scripts/stylo.py"
            if path.is_file():
                return path.resolve()
    if not folder:
        from orchestra import locations

        installed = locations([])["stylophone"]
        if installed:
            return installed.resolve()
    raise FileNotFoundError(
        "Install Stylophone Composer or pass --stylophone-dir PATH to its repository or skill. Use --export-stylophone --out PREFIX for score-only exchange."
    )


def combine_midi(first, second, target):
    """Preserve Omnichord channels and reserve GM channel 10 for drums."""
    omni, stylo = mido.MidiFile(first), mido.MidiFile(second)
    if omni.ticks_per_beat != PPQ or stylo.ticks_per_beat != PPQ:
        raise ValueError("Expected two 960 PPQ scores")

    def timing(mid):
        return [
            (m.type, m.dict()) for m in mid.tracks[0] if m.type in ("set_tempo", "time_signature")
        ]

    if timing(omni) != timing(stylo):
        raise ValueError("MIDI tempo or meter mismatch")
    free = [6, 7, 8, 10, 11, 12, 13, 14, 15]
    for track in omni.tracks[1:]:
        track.name = "Omnichord / " + track.name
    for index, track in enumerate(stylo.tracks[1:]):
        track.name = "Stylophone / " + track.name
        for msg in track:
            if hasattr(msg, "channel"):
                msg.channel = free[index]
        omni.tracks.append(track)
    omni.save(target)


def write_score(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")


def mix(first, second, dest, settings, mp3):
    if not isinstance(settings, dict) or set(settings) - {"omnichordDb", "stylophoneDb", "lufs"}:
        raise ValueError("duetMix accepts omnichordDb, stylophoneDb and lufs")
    target = settings.get("lufs", -17)
    if not -35 <= target <= -8:
        raise ValueError("Use duetMix lufs from -35 to -8")
    layers = []
    for path, name, default in [(first, "omnichord", 0), (second, "stylophone", -3)]:
        x, sr = sf.read(str(path) + ".wav", always_2d=True)
        db = settings.get(name + "Db", default)
        if sr != SR or not -60 <= db <= 12 or x.shape[1] not in (1, 2):
            raise ValueError("Use 48 kHz mono or stereo and levels from -60 to +12 dB")
        if x.shape[1] == 1:
            x = np.repeat(x, 2, axis=1) / math.sqrt(2)
        layers.append(x * 10 ** (db / 20))
    if layers[0].shape != layers[1].shape:
        raise ValueError("Instrument durations differ")
    total = layers[0] + layers[1]
    level = pyln.Meter(SR).integrated_loudness(total)
    if not math.isfinite(level):
        raise ValueError("Silent duet")
    gain = min(10 ** ((target - level) / 20), 0.8 / max(np.abs(x).max() for x in [total, *layers]))
    for name, x in zip(("omnichord", "stylophone"), layers):
        sf.write(f"{dest}.{name}.wav", x * gain, SR, subtype="PCM_24")
    total *= gain
    sf.write(f"{dest}.wav", total, SR, subtype="PCM_24")
    if mp3:
        sf.write(f"{dest}.mp3", total, SR, compression_level=0.15)
    print(
        f"{dest} | {len(total) / SR:.3f} s | {level + 20 * math.log10(gain):.1f} LUFS | stereo duet"
    )


def render_duet(score, dest, mp3, folder, arrange, render, export=None):
    if not isinstance(score.get("stylophone"), dict):
        raise TypeError("stylophone must be a score object")
    score = dict(score)
    for field in ("meter", "bpm", "a4", "seconds", "tail"):
        if field in score["stylophone"]:
            score.setdefault(field, score["stylophone"][field])
    events, duration = arrange(score)
    if not 1 <= duration <= 600:
        raise ValueError("Use a duet length of 1 to 600 seconds")
    stylo = expand(score, events, duration)
    variable = len(events.tempo.rates) > 1 or score.get("meter") == "6/8"
    if variable:
        # Keep an editable score on its natural beat grid plus a separate clock file.
        timing = {
            "seconds": duration,
            "meter": score.get("meter", 4),
            "bpm": score.get("bpm", 90),
            "tempoMap": score.get("tempoMap", []),
            "bars": [{k: bar[k] for k in ("bpm", "endBpm") if k in bar} for bar in score["bars"]],
        }
        stylo["bpm"] = max(events.tempo.rates)
        stylo["seconds"] = min(600, events.tempo.beats(duration) * 60 / stylo["bpm"])
    else:
        stylo["bpm"] = events.tempo.rates[0]
    if export:
        if variable:
            write_score(export.with_suffix(".tempo.json"), timing)
        write_score(export, stylo)
        return
    cli = locate(folder)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if any(
        f.name.startswith(dest.name + ".") and f.name != dest.name + ".json"
        for f in dest.parent.iterdir()
    ):
        raise FileExistsError("Use a fresh duet output prefix, separate from the input score")
    with tempfile.TemporaryDirectory() as tmp:
        first, second = Path(tmp) / "omnichord", Path(tmp) / "stylophone"
        score_path = second.with_suffix(".json")
        write_score(score_path, stylo)
        render(score, first)
        if variable:
            sidecar = second.with_suffix(".tempo.json")
            write_score(sidecar, timing)
            command = [
                str(Path(__file__).with_name("duet_clock.py")),
                str(cli),
                str(second),
                str(first.with_suffix(".mid")),
                str(sidecar),
            ]
        else:
            command = [str(cli), "--score", str(score_path), "--out", str(second)]
        subprocess.run([sys.executable, "-B", *command], check=True)
        out = Path(tmp) / "master"
        combine_midi(first.with_suffix(".mid"), second.with_suffix(".mid"), out.with_suffix(".mid"))
        mix(first, second, out, score.get("duetMix", {}), mp3)
        for f in Path(tmp).iterdir():
            if f.stem == "master" or f.name.startswith("master."):
                suffix = f.name[len("master") :]
            elif (
                f.suffix == ".mid"
                or f.name.endswith(".tabs.txt")
                or f == score_path
                or f.name == "stylophone.tempo.json"
            ):
                suffix = "." + f.name
            else:
                continue
            with Path(str(dest) + suffix).open("xb") as stream, f.open("rb") as src:
                shutil.copyfileobj(src, stream)
    print("Duet exported to", dest)
