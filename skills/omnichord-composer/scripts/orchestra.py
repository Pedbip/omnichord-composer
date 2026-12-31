"""Offline Composer sessions. Each companion owns its score and sound engine."""

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import duet
import mido
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal
from tempo import PPQ, meter_beats

SR = 48000
ENGINES = {
    "handpan": "handpan.py",
    "liven-ambient": "liven.py",
    "kaossilator": "kaossilator.py",
    "chiptune": "chip.cjs",
    "handmusic": "handmusic.py",
    "seaboard": "seaboard.py",
    "theremin": "theremin.py",
    "stylophone": "stylo.py",
}


def marketplace(name, slug):
    # Only search the named Composer marketplace and matching plugin directory.
    slug_market = "pedbip-" + ("liven" if name == "liven-ambient" else name)
    for home in [
        Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")),
        Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")),
    ]:
        base = home / "plugins" / "cache" / slug_market / slug
        if base.is_dir():
            for version in sorted(base.iterdir(), key=lambda d: d.stat().st_mtime, reverse=True):
                yield version / "skills" / slug


def locations(overrides):
    roots = {}
    for arg in overrides:
        name, sep, folder = arg.partition("=")
        if not sep or not folder or name not in ENGINES or name in roots:
            raise ValueError("Use one --composer-dir NAME=PATH for each companion")
        roots[name] = Path(folder).expanduser().resolve()
    here = Path(__file__).resolve().parents[1]
    defaults = [
        here.parent,
        Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "skills",
        Path.home() / ".claude" / "skills",
        Path.home() / ".agents" / "skills",
    ]
    result = {}
    for name, filename in ENGINES.items():
        slug = name + "-composer"
        paths = (
            [roots[name], roots[name] / "skills" / slug]
            if name in roots
            else [*(base / slug for base in defaults), *marketplace(name, slug)]
        )
        result[name] = next(
            (p / "scripts" / filename for p in paths if (p / "scripts" / filename).is_file()), None
        )
    return result


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf8")


def native(script, score, dest):
    path = dest.parent.parent / (dest.name + ".json")
    write(path, score)
    if script.suffix == ".cjs":
        folder = dest.parent / (dest.name + "-node")
        command = ["node", str(script), "render", str(path), str(folder)]
    else:
        command = [sys.executable, "-B", str(script), "--score", str(path), "--out", str(dest)]
    result = subprocess.run(
        command, check=False, capture_output=True, encoding="utf8", errors="replace"
    )
    if result.returncode:
        raise ValueError(f"{dest.name} render failed\n" + (result.stderr or result.stdout)[-1800:])
    if script.suffix == ".cjs":
        for file, ext in (("mix.wav", ".wav"), ("notas.mid", ".mid")):
            shutil.move(folder / file, dest.with_suffix(ext))
    shutil.copyfile(path, dest.with_suffix(".json"))
    for ext in (".wav", ".mid"):
        if not dest.with_suffix(ext).is_file():
            raise ValueError(f"{dest.name} produced no {ext} file")


def stream(path, clock, offset):
    """Project a native MIDI clock onto the session without collapsing MPE ports."""
    midi = mido.MidiFile(path)
    if midi.type == 2 or midi.ticks_per_beat <= 0:
        raise ValueError(f"Expected a synchronous metrical MIDI file for {path.stem}")
    messages = []
    for track in midi.tracks:
        port = tick = 0
        for msg in track:
            tick += msg.time
            if msg.type == "midi_port":
                port = msg.port
            elif not msg.is_meta or msg.type == "set_tempo":
                messages.append((tick, port, msg))
    t, previous, tempo = offset, 0, 500000
    for tick, port, msg in sorted(messages, key=lambda row: row[0]):
        t += mido.tick2second(tick - previous, midi.ticks_per_beat, tempo)
        previous = tick
        if msg.type == "set_tempo":
            tempo = msg.tempo
        else:
            yield round(clock.beats(t) * PPQ), port, msg


def follow_part(track, sources, count, meter):
    """Trigger Stylophone synth voices from any guest's MIDI attacks."""
    name = track.pop("followPart")
    if (
        name not in sources
        or track.get("voice") not in duet.SYNTHS
        or "bars" in track
        or "follow" in track
    ):
        raise ValueError("Use followPart with a guest ID and a synth voice without bars or follow")
    shift = track.pop("shift", 0)
    fixed = track.pop("triggerNote", None)
    gate = track.pop("triggerGate", 0.32)
    if (
        type(shift) is not int
        or (fixed is not None and type(fixed) is not int)
        or not 0 < gate <= meter
    ):
        raise ValueError("Use integer shift, integer MIDI triggerNote and triggerGate within a bar")
    rows = [[] for _ in range(count)]
    previous = {}
    for tick, _, msg in sources[name]:
        if msg.type != "note_on" or not msg.velocity:
            continue
        bar, local = divmod(tick, PPQ * meter)
        if bar >= count:
            raise ValueError(f"{name} has triggers beyond the final bar")
        n = (msg.note if fixed is None else fixed) + shift
        if not 24 <= n <= 96:
            raise ValueError(f"{name} MIDI {n} outside C1–C7. Set shift or triggerNote.")
        if n in previous:
            last, event = previous[n]
            if last == tick:
                event[3] = max(event[3], msg.velocity / 127)
                continue
            event[2] = min(event[2], (tick - last) / PPQ)
        pitch = duet.PITCHES[n % 12] + str(n // 12 - 1)
        event = [local / PPQ, pitch, min(gate, count * meter - tick / PPQ), msg.velocity / 127]
        previous[n] = (tick, event)
        rows[bar].append(event)
    if not previous:
        raise ValueError(f"No MIDI triggers from {name}")
    track["bars"] = rows


def combine(conductor, sources, duration, clock, path):
    """Keep one MIDI port per instrument so MPE, drums and bends stay independent."""
    out = mido.MidiFile(type=1, ticks_per_beat=PPQ)
    out.tracks.append(mido.MidiFile(conductor).tracks[0])
    last = round(clock.beats(duration) * PPQ)
    ports = {}
    port = 0
    for name, events in sources.items():
        channels = sorted({v for _, v, _ in events})
        ports[name] = []
        for original in channels:
            if port > 127:
                raise ValueError("Combined MIDI exceeds 128 ports")
            tr = out.add_track(name=name if len(channels) == 1 else f"{name} {original}")
            tr.append(mido.MetaMessage("midi_port", port=port))
            ports[name].append(port)
            port += 1
            prev = 0
            for tick, group, msg in events:
                if group != original:
                    continue
                if tick >= last and msg.type == "note_on" and msg.velocity:
                    raise ValueError(f"{name} has a note beyond the session. Extend the score.")
                tick = min(tick, last)
                tr.append(msg.copy(time=tick - prev))
                prev = tick
            tr.append(mido.MetaMessage("end_of_track", time=last - prev))
    out.save(path)
    return ports


def audio(path, start, frames, db):
    if type(db) not in (int, float) or not -60 <= db <= 12:
        raise ValueError("gainDb must be between -60 and 12")
    x, rate = sf.read(path, always_2d=True)
    if x.shape[1] not in (1, 2) or not np.isfinite(x).all():
        raise ValueError(f"Invalid audio in {path.name}")
    if rate != SR:
        gcd = math.gcd(rate, SR)
        x = signal.resample_poly(x, SR // gcd, rate // gcd, axis=0)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1) / math.sqrt(2)
    offset = round(start * SR)
    n = min(len(x), frames - offset)
    if n <= 0 or not np.any(x[:n]):
        raise ValueError(f"No audible audio inside the session for {path.name}")
    if n < len(x):
        fade = min(2400, n)
        x[n - fade : n] *= np.linspace(1, 0, fade)[:, None]
        if np.max(abs(x[n:])) > 0.001:
            print(f"{path.name} release trimmed at session end")
    return offset, x[:n] * 10 ** (db / 20)


def mix(folder, parts, duration, target, mp3):
    if not -35 <= target <= -8:
        raise ValueError("Use mixLufs between -35 and -8")
    frames = round(duration * SR)
    total = np.zeros((frames, 2))
    peak = 0
    for name, (at, db) in parts.items():
        offset, x = audio(folder / (name + ".wav"), at, frames, db)
        peak = max(peak, np.max(abs(x)))
        total[offset : offset + len(x)] += x
    level = pyln.Meter(SR).integrated_loudness(total)
    if not np.isfinite(level):
        raise ValueError("The combined mix is silent")
    gain = min(10 ** ((target - level) / 20), 0.8 / max(peak, np.max(abs(total))))
    for name, (at, db) in parts.items():
        offset, x = audio(folder / (name + ".wav"), at, frames, db)
        stem = np.zeros_like(total)
        stem[offset : offset + len(x)] = x * gain
        sf.write(folder / (name + ".wav"), stem, SR, subtype="PCM_24")
    total *= gain
    sf.write(folder / "mix.wav", total, SR, subtype="PCM_24")
    if mp3:
        sf.write(folder / "mix.mp3", total, SR, compression_level=0.15)
    return round(level + 20 * math.log10(gain), 2)


def render_group(score, dest, mp3, overrides, arrange, render):
    from copy import deepcopy

    if dest.exists():
        raise FileExistsError("Use a fresh output directory for an ensemble")
    guests = score["ensemble"]
    if not isinstance(guests, dict) or not 1 <= len(guests) <= 24:
        raise ValueError("ensemble needs 1–24 named guest scores")
    scripts = locations(overrides)
    required = {"stylophone"} if "stylophone" in score else set()
    for name, part in guests.items():
        if (
            not re.fullmatch("[a-z][a-z0-9_-]{0,35}", name)
            or name
            in {
                "mix",
                "guide",
                "session",
                "omnichord",
                "stylophone",
                "manifest",
                "clock",
                "aux",
                "nul",
                "con",
                "prn",
            }
            or re.fullmatch("(com|lpt)[1-9]", name)
        ):
            raise ValueError(f"Choose a simple distinct lowercase part ID instead of {name}")
        if not isinstance(part, dict) or set(part) - {
            "composer",
            "score",
            "at",
            "gainDb",
            "freeTime",
        }:
            raise ValueError(f"Invalid options for {name}")
        kind = part.get("composer", name)
        if kind not in ENGINES or kind == "stylophone":
            raise ValueError("Use an installed guest name. Put Stylophone at the score root.")
        if (
            not isinstance(part.get("score"), dict)
            or {"stylophone", "omnichord", "ensemble"} & part["score"].keys()
        ):
            raise ValueError(f"{name} needs a standalone native score")
        required.add(kind)
    missing = [n for n in sorted(required) if not scripts[n]]
    if missing:
        raise ValueError(
            "Install the following skills or set --composer-dir NAME=PATH: " + ", ".join(missing)
        )
    if "chiptune" in required and not shutil.which("node"):
        raise ValueError("Chiptune Composer requires Node.js 18+")
    ev, duration = arrange(score)
    if not 1 <= duration <= 600:
        raise ValueError("Ensembles support 1–600 seconds")
    clock = ev.tempo
    meter = meter_beats(score)
    count = len(score["bars"])
    parts = {}
    sources = {}
    levels = score.get("duetMix", {})
    if not isinstance(levels, dict) or set(levels) - {"omnichordDb", "stylophoneDb", "lufs"}:
        raise ValueError("Use omnichordDb, stylophoneDb and lufs in duetMix")
    if type(score.get("includeOmnichord", True)) is not bool:
        raise ValueError("Use true or false for includeOmnichord")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        scratch = Path(temp)
        folder = scratch / "session"
        folder.mkdir()
        write(folder / "session.json", score)
        root = {
            k: v
            for k, v in score.items()
            if k not in ("ensemble", "stylophone", "duetMix", "mixLufs", "includeOmnichord")
        }
        write(
            folder / ("omnichord.json" if score.get("includeOmnichord", True) else "guide.json"),
            root,
        )
        if score.get("includeOmnichord", True):
            render(root, folder / "omnichord")
            conductor = folder / "omnichord.mid"
            parts["omnichord"] = (0, levels.get("omnichordDb", 0))
            sources["omnichord"] = list(stream(conductor, clock, 0))
        else:
            from miditx import save_midi

            conductor = scratch / "guide.mid"
            save_midi(conductor, ev, root, duration)
        for name, part in guests.items():
            kind = part.get("composer", name)
            data = dict(part["score"])
            at = part.get("at", 0)
            if not 0 <= at < count * meter:
                raise ValueError(f"{name} at must be within the score in quarter notes")
            start = clock.at(at)
            rate = clock.rates[sum(p <= at for p in clock.positions) - 1]
            free = part.get("freeTime", False)
            if type(free) is not bool:
                raise ValueError("Use true or false for freeTime")
            mapped = False
            if kind == "handpan":
                data.setdefault("meter", meter)
            if kind in ("handmusic", "chiptune"):
                data.setdefault("beats", meter)
            if not free:
                if data.get("tempoMap") or data.get("speed", 1) != 1:
                    raise ValueError(
                        f"{name} has a private clock. Use the session clock or freeTime."
                    )
                if kind == "handpan":
                    if any("bpm" in b or "endBpm" in b for b in data.get("bars", [])):
                        raise ValueError(
                            f"{name} needs tempo changes at the session root or freeTime"
                        )
                    if at == 0 and len(clock.rates) > 1:
                        data["bars"] = [
                            {k: b[k] for k in ("bpm", "endBpm") if k in b} for b in score["bars"]
                        ]
                        data["meter"] = score.get("meter", 4)
                        data["tempoMap"] = score.get("tempoMap", [])
                        rate = score.get("bpm", 90)
                        mapped = True
                if kind == "theremin" and len(clock.rates) > 1:
                    data["tempoMap"] = [
                        [beat - at, bpm]
                        for beat, bpm in zip(clock.positions, clock.rates)
                        if beat > at
                    ]
                    mapped = True
                if data.get("bpm", rate) != rate:
                    raise ValueError(f"{name} must share the local BPM or use freeTime")
                if kind in ("handpan", "theremin"):
                    a4 = score.get("a4", 440)
                    if data.setdefault("a4", a4) != a4:
                        raise ValueError(f"{name} must share the session tuning or use freeTime")
            data.setdefault("bpm", rate)
            native(scripts[kind], data, folder / name)
            events = list(stream(folder / (name + ".mid"), clock, start))
            final_attack = max(
                (t for t, _, m in events if m.type == "note_on" and m.velocity), default=0
            )
            if not (free or mapped) and any(
                at < p and p * PPQ <= final_attack for p in clock.positions
            ):
                raise ValueError(f"{name} crosses a tempo change. Split the part or use freeTime.")
            sources[name] = events
            parts[name] = (start, part.get("gainDb", -6))
        if "stylophone" in score:
            local = deepcopy(score["stylophone"])
            for t in local.get("tracks", [local]):
                if "followPart" in t:
                    follow_part(t, sources, count, meter)
            data = duet.expand(dict(score, stylophone=local), ev, duration)
            prefix = folder / "stylophone"
            if len(clock.rates) > 1 or score.get("meter") == "6/8":
                timing = {k: score[k] for k in ("bpm", "meter", "tempoMap", "bars") if k in score}
                timing["seconds"] = duration
                write(folder / "clock.json", timing)
                data["bpm"] = max(clock.rates)
                data["seconds"] = min(600, clock.beats(duration) * 60 / data["bpm"])
                write(prefix.with_suffix(".json"), data)
                subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(Path(__file__).with_name("duet_clock.py")),
                        str(scripts["stylophone"]),
                        str(prefix),
                        str(conductor),
                        str(folder / "clock.json"),
                    ],
                    check=True,
                )
            else:
                native(scripts["stylophone"], data, prefix)
            parts["stylophone"] = (0, levels.get("stylophoneDb", -3))
            sources["stylophone"] = list(stream(prefix.with_suffix(".mid"), clock, 0))
        ports = combine(conductor, sources, duration, clock, folder / "mix.mid")
        loudness = mix(folder, parts, duration, score.get("mixLufs", levels.get("lufs", -17)), mp3)
        write(
            folder / "manifest.json",
            {
                "seconds": duration,
                "lufs": loudness,
                "sampleRate": SR,
                "parts": {
                    name: {"ports": ports[name], "startSeconds": at, "gainDb": db}
                    for name, (at, db) in parts.items()
                },
            },
        )
        folder.rename(dest)
    print(f"{dest} | {len(parts)} parts | {duration:.3f} s | {loudness} LUFS")
