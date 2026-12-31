"""Original electronic chord harp for offline scoring. Native v4 and legacy v2 engines."""

import argparse
import csv
import json
import math
import re
import sys
from itertools import pairwise
from pathlib import Path

import analog
import models
import native84
import numpy as np
import om84
import percussion as kit_sound
import pyloudnorm as pyln
import sample_bank
import soundfile as sf
from miditx import live_messages, save_midi, transmit
from rhythm import BEATS, COMP, DRUMS, drum, drums
from scipy import signal
from tempo import TempoMap, meter_beats

SR = 48000
TAU = 2 * np.pi
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
# OM-108: fifth omitted for 7ths and dim7. add9 no3 is an empirical estimate.
SHAPES = {
    "": (0, 4, 7),
    "m": (0, 3, 7),
    "7": (0, 4, 10),
    "maj7": (0, 4, 11),
    "m7": (0, 3, 10),
    "aug": (0, 4, 8),
    "dim": (0, 3, 9),
    "sus4": (0, 5, 7),
    "add9": (0, 2, 7),
}
# Main, secondary, GM program (zero-based). GM is a listening aid only.
VOICES = {
    "omni1": ("pulse", "trem", 80),
    "omni2": ("pulse", "strings", 80),
    "harp": ("harp", "strings", 46),
    "celeste": ("celeste", "strings", 8),
    "piano": ("piano", "strings", 0),
    "guitar": ("guitar", "octaves", 25),
    "fm": ("fm", "pad", 5),
    "organ": ("organ", "octaves", 16),
    "vibes": ("vibes", "strings", 11),
    "banjo": ("banjo", "strings", 105),
}
# Additive approximations. attack s, decay time constant s, partials (ratio, weight).
BANK = {
    "harp": (
        0.004,
        0.67,
        [(1, 1), (2, 0.46), (3, 0.27), (4, 0.09), (5, 0.11), (6, 0.04)],
    ),
    "celeste": (
        0.003,
        0.84,
        [(1, 1), (2.003, 0.14), (3.99, 0.29), (5.46, 0.17), (9.1, 0.07)],
    ),
    "piano": (
        0.005,
        0.76,
        [
            (1, 1),
            (2.001, 0.65),
            (3.004, 0.27),
            (4.01, 0.23),
            (5.02, 0.14),
            (7.05, 0.06),
        ],
    ),
    "guitar": (
        0.003,
        0.47,
        [(1, 1), (2, 0.58), (3, 0.16), (4, 0.28), (5, 0.15), (6, 0.13), (8, 0.05)],
    ),
    "organ": (
        0.012,
        0,
        [(1, 0.96), (1.5, 0.31), (2, 0.71), (3, 0.26), (4, 0.22), (6, 0.09)],
    ),
    "vibes": (0.004, 1.06, [(1, 1), (3.997, 0.27), (10.02, 0.11)]),
    "banjo": (
        0.002,
        0.19,
        [(1, 0.75), (2, 1), (3, 0.65), (4, 0.29), (5, 0.33), (7, 0.21), (9, 0.13)],
    ),
    "chord": (0.053, 0, [(1, 0.9), (2, 0.24), (3, 0.20), (4, 0.06), (5, 0.055)]),
    "bass": (0.009, 0.66, [(1, 1), (2, 0.49), (3, 0.24), (4, 0.08), (5, 0.09)]),
    "strings": (
        0.085,
        0,
        [(1, 1), (2, 0.55), (3, 0.30), (4, 0.21), (5, 0.14), (6, 0.07)],
    ),
    "octaves": (0.075, 0, [(1, 1), (2, 0.85), (3, 0.25), (4, 0.38), (6, 0.13)]),
    "pad": (0.12, 0, [(1, 1), (2, 0.19), (3, 0.12), (5, 0.04)]),
}
LEGACY = {
    "om27": ("harp27", None, 46),
    "om84": ("pulse", "trem", 80),
    "strings": ("strings", None, 50),
    "marimba": ("marimba", None, 12),
    "steeldrum": ("steeldrum", None, 114),
    "flute": ("flute", None, 73),
    "brass": ("brass", None, 61),
    "jazzorgan": ("jazzorgan", None, 17),
    "chimes": ("chimes", None, 14),
    "synth": ("synth", None, 81),
}
KEYBOARD_ONLY = {
    "trumpet": 56,
    "harmonica": 22,
    "electricbass": 33,
    "humanvoice": 53,
    "calliope": 82,
}
ALL_VOICES = {**VOICES, **LEGACY, **{k: (k, None, v) for k, v in KEYBOARD_ONLY.items()}}
BANK.update(
    {
        "trumpet": (
            0.028,
            0,
            [(1, 1), (2, 0.75), (3, 0.59), (4, 0.43), (5, 0.32), (6, 0.25), (7, 0.16), (8, 0.10)],
        ),
        "harmonica": (
            0.018,
            0,
            [(1, 1), (2, 0.39), (3, 0.54), (4, 0.18), (5, 0.20), (6, 0.09), (7, 0.08)],
        ),
        "electricbass": (
            0.003,
            0.42,
            [(1, 1), (2, 0.61), (3, 0.28), (4, 0.19), (6, 0.10), (7, 0.065)],
        ),
        "humanvoice": (0.074, 0, [(i, 0.76 / i) for i in range(1, 19)]),
        "calliope": (
            0.013,
            0,
            [(1, 1), (2.004, 0.47), (3, 0.087), (4.008, 0.19), (5, 0.059), (8, 0.046)],
        ),
    }
)
BANK.update(
    {
        "harp27": (
            0.003,
            0.54,
            [
                (1, 1),
                (2, 0.42),
                (3, 0.21),
                (4, 0.12),
                (5, 0.069),
                (7, 0.061),
                (9, 0.03),
            ],
        ),
        "marimba": (0.002, 0.37, [(1, 1), (4, 0.29), (9.93, 0.17), (17.5, 0.075)]),
        "steeldrum": (
            0.0025,
            0.51,
            [(1, 1), (2.009, 0.70), (2.99, 0.53), (4.58, 0.13), (5.2, 0.18)],
        ),
        "flute": (0.038, 0, [(1, 1), (2, 0.129), (3, 0.16), (4, 0.06), (5, 0.028)]),
        "brass": (0.024, 0, [(i, 1.1 / i**0.8) for i in range(1, 15)]),
        "jazzorgan": (
            0.006,
            0,
            [
                (0.5, 0.38),
                (1, 0.89),
                (1.5, 0.59),
                (2, 0.81),
                (3, 0.32),
                (4, 0.21),
                (6, 0.19),
            ],
        ),
        "chimes": (
            0.002,
            1.1,
            [
                (1, 0.8),
                (1.49, 0.39),
                (2.017, 0.64),
                (2.68, 0.35),
                (4.08, 0.21),
                (5.44, 0.25),
            ],
        ),
        "synth": (0.014, 0, [(k, (-1) ** (k - 1) / k) for k in range(1, 15)]),
    }
)

MODEL_DEFAULTS = models.DEFAULTS


def pitch(s):
    s = s.replace("♭", "b").replace("♯", "#")
    m = re.fullmatch(r"([A-G])([#b]?)(.*)", s)
    if not m:
        raise ValueError("Invalid note: " + s)
    root, accidental, rest = m.groups()
    return NAMES.index(root) + {"#": 1, "b": -1, "": 0}[accidental], rest


def midi(s):
    if isinstance(s, int):
        return s
    pc, octave = pitch(s)
    return 12 * (int(octave) + 1) + pc


def label(n):
    return NAMES[n % 12] + str(n // 12 - 1)


def freq(n, a4=440):
    return a4 * 2 ** ((n - 69) / 12)


def plate(symbol, transpose=0, add9="no3"):
    pc, kind = pitch(symbol)
    kind = {"M7": "maj7", "maj": ""}.get(kind, kind)
    if kind not in SHAPES:
        raise ValueError("Unknown chord: " + symbol)
    # Suzuki OM-108 p.49. Preserve degree order even when a fifth wraps down.
    if add9 not in ("no3", "no5", "fifthFirst"):
        raise ValueError("Choose no3, no5 or fifthFirst for add9")
    shape = SHAPES[kind]
    if kind == "add9":
        shape = {"no3": shape, "no5": (0, 4, 14), "fifthFirst": (0, 7, 14)}[add9]
    tones = [54 + (pc + d - 6) % 12 + transpose for d in shape]
    return [tones[i % 3] + 12 * (i // 3) for i in range(13)]


PANEL_ROOTS = ["Db", "Ab", "Eb", "Bb", "F", "C", "G", "D", "A", "E", "B", "F#"]


def buttons(root, quality):
    """OM-108 combinations. The adjacent column is a fourth above the root."""
    left = PANEL_ROOTS[PANEL_ROOTS.index(root) - 1]
    return {
        "": f"{root} major",
        "m": f"{root} minor",
        "7": f"{root} seventh",
        "maj7": f"{root} major + {root} seventh",
        "m7": f"{root} minor + {root} seventh",
        "aug": f"{root} major + {root} minor + {root} seventh",
        "dim": f"{root} major + {root} minor",
        "sus4": f"{root} major + {left} seventh",
        "add9": f"{root} major + {left} minor",
    }[quality]


def tables(dest):
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "frequencies.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["MIDI", "note"] + [f"A4_{a}_Hz" for a in range(434, 447)])
        for n in range(128):
            w.writerow([n, label(n)] + [f"{freq(n, a):.5f}" for a in range(434, 447)])
    with (dest / "chords.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(
            ["symbol", "OM-108 buttons", "intervals", "first three contacts", "panels", "voicing"]
        )
        for root in PANEL_ROOTS:
            for suffix, intervals in SHAPES.items():
                symbol = root + suffix
                names = [
                    m
                    for m, v in models.PANELS.items()
                    if models.ROOTS[pitch(root)[0] % 12] in v["roots"] and suffix in v["qualities"]
                ]
                w.writerow(
                    [
                        symbol,
                        buttons(root, suffix),
                        " ".join(map(str, intervals)),
                        " ".join(map(label, plate(symbol)[:3])),
                        " ".join(names),
                        "estimated no3" if suffix == "add9" else "calculated",
                    ]
                )
    with (dest / "strumplate.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["chord", "position_0_12", "note", "MIDI", "Hz_A440", "model"])
        for root in PANEL_ROOTS:
            for shape in SHAPES:
                for i, n in enumerate(plate(root + shape)):
                    w.writerow(
                        [
                            root + shape,
                            i,
                            label(n),
                            n,
                            f"{freq(n):.5f}",
                            "estimated no3" if shape == "add9" else "calculated",
                        ]
                    )


def tone(name, n, gate, sus, a4, offset, vibrato=0):
    """Additive keyboard voices and legacy v2 synthesis."""
    f = freq(n, a4)
    release = {"bass": 0.073, "chord": 0.12, "organ": 0.063, "steady": 0.05}.get(name, 0.17 * sus)
    length = gate + min(4.5, release * 7.5)
    t = np.arange(round(SR * length)) / SR
    bend = 1.32 * np.sin(TAU * 0.39 * (offset + t)) + 0.6 * np.sin(TAU * 4.73 * (offset + t))
    x = TAU * f * t + TAU * f * 0.000032 * bend
    if vibrato:
        x += f * (2 ** (vibrato / 1200) - 1) / 5.1 * np.sin(TAU * 5.1 * (offset + t))
    x -= x[0]
    y = np.zeros_like(t)
    if name in ("pulse", "trem", "steady"):
        # A narrow pulse through a gentle low pass, synthesized directly as a Fourier series.
        duty = 0.295
        attack = 0.004
        decay = 0 if name == "steady" else 0.48 * sus
        partials = [
            (
                k,
                np.sin(np.pi * k * duty)
                / (k * np.sin(np.pi * duty))
                / np.sqrt(1 + (k * f / 2500) ** 4),
            )
            for k in range(1, 18)
        ]
    elif name == "fm":
        attack, decay, partials = 0.005, 0.69, []
        index = min(1.48, max(0.0, (SR * 0.44 / f - 1) / 5))
        y = np.sin(x + index * np.exp(-t / 0.185) * np.sin(x * 2))
    else:
        attack, decay, partials = BANK[name]
    for ratio, level in partials:
        if f * ratio > SR * 0.45:
            continue
        if name == "humanvoice":
            hz = f * ratio
            level *= (
                0.5
                + 2.8 * np.exp(-(((hz - 760) / 195) ** 2))
                + 1.7 * np.exp(-(((hz - 1190) / 230) ** 2))
                + np.exp(-(((hz - 2550) / 300) ** 2))
            )
        partial = np.sin(x * ratio)
        if (
            name
            in (
                "organ",
                "chord",
                "strings",
                "octaves",
                "pad",
                "piano",
                "synth",
                "jazzorgan",
            )
            and ratio <= 3
        ):
            partial = (
                0.58 * partial
                + 0.24 * np.sin(x * ratio * 1.0025)
                + 0.18 * np.sin(x * ratio * 0.9979)
            )
        if decay and ratio > 1:
            partial *= np.exp(-t * (ratio - 1) * (0.42 if name in ("pulse", "trem") else 1.13))
        y += level * partial
    env = (1 - np.exp(-t / attack)) * np.exp(-np.maximum(t - gate, 0) / release)
    if decay:
        env *= np.exp(-t / decay)
    if name in ("trem", "vibes"):
        depth, rate = (0.43, 5.65) if name == "trem" else (0.19, 4.9)
        env *= 1 - depth + depth * np.sin(TAU * rate * (t + offset))
    env *= np.clip((length - t) * 100, 0, 1)
    return y * env * min(1.0, (740 / f) ** 0.47)


class Performance(list):
    def __init__(self):
        super().__init__()
        self.stops = []
        self.positions = {}
        self.buttons = {}
        self.harmony = []
        self.transport = []
        self.raw = []
        self.drum_styles = {}
        self.native_timing = False
        self.models = []
        self.voices = []
        self.cc = []


def arrange(s):
    """Run the panel timeline in beats. Emit audio events and MIDI key/transport data."""
    models.panel_only(s)  # Reject an invalid root option even if all bars override it.
    rng = np.random.default_rng(s.get("seed", 84))
    tr = s.get("transpose", 0)
    meter = meter_beats(s)
    if meter not in (3, 4) or type(tr) != int or not -6 <= tr <= 6:
        raise ValueError("Use 3/4 or 4/4, 20–300 BPM and an integer transposition from -6 to 6")
    if s.get("octave", 0) not in (-1, 0, 1):
        raise ValueError("octave must be -1, 0 or 1")
    if s.get("preset", 0) not in range(5):
        raise ValueError("MIDI preset must be between 0 and 4")
    ev = Performance()
    clock = ev.tempo = TempoMap(s)
    timing = s.get("rhythmTiming", "native")
    if timing not in ("auto", "grid", "native", "tape"):
        raise ValueError("Use rhythmTiming auto, native or grid")
    # Old tape scores now use the independent sequencer model.
    native_timing = timing != "grid"

    def add(part, at, n, gate, v, sound, pan=0, sus=1, raw=False):
        if not sound or v == 0:
            return
        if not (
            isinstance(n, (int, np.integer))
            and 0 <= n <= 127
            and at >= 0
            and gate > 0
            and v > 0
            and sus > 0
            and -1 <= pan <= 1
        ):
            raise ValueError((part, at, n, gate, v, sound, pan, sus))
        (ev.raw if raw else ev).append(
            (part, clock.at(at), n, clock.gate(at, gate), v, sound, pan, sus)
        )

    held = None
    launch = None
    previous = "off"
    active_sync = False
    memory = s.get("memory", [])
    if not isinstance(memory, list) or len(memory) > 120:
        raise ValueError("memory accepts up to 120 chord symbols")
    playback = om84.Playback(s)
    memory = playback.slots
    last_bank = None
    for i, b in enumerate(s["bars"]):
        start = i * meter
        end = start + meter
        cfg = {**s, **b}
        mode = cfg.get("mode", "studio")
        if mode not in ("studio", "manual", "auto", "keyboard"):
            raise ValueError("Choose studio, manual, auto or keyboard mode")
        keyboard = mode == "keyboard"
        hold = cfg.get("hold", True)
        style = cfg.get("rhythm", "off")
        model = models.model_id(cfg.get("model", "om108"))
        if b.get("section") and (style == "off" or cfg.get("rhythmBank") == "om84"):
            raise ValueError("Intro and ending require a running studio rhythm")
        combined = ()
        if isinstance(style, list):
            if model != "om27" or not style or "waltz" in style or cfg.get("rhythmBank") == "om84":
                raise ValueError("Combine OM-27 four-beat styles only")
            choices = list(dict.fromkeys("rock1" if item == "rock" else item for item in style))
            if not all(item in models.PANELS["om27"]["rhythms"] for item in choices):
                raise ValueError("Unknown OM-27 rhythm combination")
            style = cfg["rhythm"] = choices[0]
            combined = choices[1:]
        if model == "om27" and style == "rock":
            style = cfg["rhythm"] = "rock1"

        ev.models.append(model)
        if playback.manual and (keyboard or not hold):
            raise ValueError("Pedal playback needs hold and a chord mode. Add melody directly.")
        sync = cfg.get("sync", mode == "auto" and model in ("om36", "om84")) and not keyboard
        bank = cfg.get(
            "rhythmBank",
            "om84" if model in ("om36", "om84") and style in om84.PATTERNS else "studio",
        )
        if bank not in ("om84", "studio"):
            raise ValueError("Choose om84 or studio for rhythmBank")
        default_voice, default_kit = MODEL_DEFAULTS[model]
        kit = cfg.get("kit", default_kit)
        if kit not in ("om84", "om108") or style not in (
            "off",
            *(om84.PATTERNS if bank == "om84" else BEATS),
        ):
            raise ValueError((kit, style))
        compound = s.get("meter") == "6/8"
        if style != "off":
            if compound and (bank != "om84" or style not in ("blues", "swing")):
                raise ValueError("6/8 accompaniment requires OM-84 Blues or Swing")
            if not compound and (style == "waltz") != (meter == 3):
                raise ValueError("Use 3/4 for Waltz, 6/8 for OM-84 Blues and Swing, or 4/4")
        accent = cfg.get("level", 1)
        if cfg.get("octave", 0) not in (-1, 0, 1):
            raise ValueError("octave must be -1, 0 or 1")
        if playback.manual:
            spans = [(start + a, start + z, name) for a, z, name in playback.spans(b, meter, held)]
            hit, chord = next(((a, name) for a, _, name in spans if name), (start, None))
        else:
            remembered = memory[i % len(memory)] if memory else ("C" if mode == "studio" else None)
            chord = om84.chord_symbol(b.get("chord", remembered))
            press = b.get("press", 0)
            if not 0 <= press < meter:
                raise ValueError("press falls outside the bar")
            if keyboard or chord == "-":
                held = chord = None
            if not hold:
                held = None
            hit = start + press if chord else start
            held = chord or held
            until = end if hold else min(end, hit + b.get("chordLength", 1))
            if until <= hit:
                raise ValueError("chordLength must be positive")
            spans = [(hit, until, held)]
        # A chord held into a new bar must also fit its model and panel setting.
        try:
            models.selectors(model, cfg)
            models.validate(model, cfg, memory, [*memory, *(name for _, _, name in spans)], pitch)
        except models.PanelError as exc:
            raise models.PanelError(
                f"Bar {i} (zero-based) — {exc}. See --models for panel choices. "
                'For a cross-model arrangement use "panelOnly": false or --creative.'
            ) from None
        off = b.get("instantOff")
        if off is not None and not 0 <= off <= meter:
            raise ValueError("instantOff falls outside the bar")
        stop = off is not None and (sync or (model != "om108"))
        if stop:
            ev.stops.append(clock.at(start + off))
        bar_limit = start + off if stop else end
        if launch is not None and (
            style == "off" or previous != style or last_bank != bank or active_sync != sync
        ):
            if style == "off" or active_sync != sync:
                ev.transport.append((clock.at(start), "stop"))
                launch = None
            else:
                launch = start
        active_sync = sync
        previous, last_bank = style, bank
        if launch is None and style != "off" and (not sync or chord):
            initial = hit if sync else start
            if initial < bar_limit:
                launch = initial
                ev.transport.append((clock.at(launch), "start"))
        voice = cfg.get("voice", default_voice)
        ev.voices.append(voice)
        if voice not in ALL_VOICES or voice in KEYBOARD_ONLY:
            raise ValueError(
                f"Unknown strumplate selector {voice}. Use --models to list panel voices."
            )
        main, sub, _ = ALL_VOICES[voice]
        sus = cfg.get("sustain", 1.15)
        amount = cfg.get("sub", 0.31 if model in ("om84", "om108") else 0)
        if model == "om36" and voice == "om84":
            amount = 0
        pad = cfg.get("pad", 0.26)
        drum_level = cfg.get("drum", 0.65)
        key = cfg.get(
            "key",
            "omni1"
            if model == "om84"
            else "organ"
            if model in ("om250m", "om300")
            else voice
            if keyboard or model == "om200m"
            else "omni2",
        )
        if key not in ALL_VOICES:
            raise ValueError(f"Unknown keyboard selector {key}")
        ev.cc.append(
            (
                clock.at(start),
                [
                    cfg.get("main", 1),
                    pad,
                    pad,
                    cfg.get("keySub", 0.13) if keyboard else amount,
                    drum_level,
                ],
                sus,
            )
        )
        sweeps = b.get(
            "sweeps",
            [[0, 0, 5, 0.48, 0.7]] if mode == "studio" and not playback.manual else [],
        )
        if sweeps and not any(name for _, _, name in spans):
            raise ValueError("The strumplate needs an active chord. Use hits for drums.")

        def percussion(
            at,
            n,
            v,
            start=start,
            bar_limit=bar_limit,
            accent=accent,
            drum_level=drum_level,
            kit=kit,
            shift=0,
            panel=None,
        ):
            if n not in DRUMS:
                raise ValueError(f"Invalid MIDI drum note: {n}")
            if start <= at < bar_limit:
                if shift:
                    at = clock.beats(max(0, clock.at(at) + shift))
                    if at >= bar_limit:
                        return
                if panel and kit == "om84":
                    ev.drum_styles[clock.at(at), n] = panel
                add(
                    "drums",
                    at,
                    n,
                    0.15,
                    v * accent * drum_level,
                    kit,
                    -0.24 if n in (42, 46) else 0.07,
                )

        cycles = []
        if launch is not None:
            first_cycle = max(0, int((start - launch) // meter))
            for cycle in (first_cycle, first_cycle + 1):
                origin = launch + cycle * meter
                if origin >= bar_limit:
                    continue
                cycles.append((cycle, origin))
                fill = b.get("fill", False)
                hits = (
                    om84.pattern(style, cycle, 0, "", fill, compound)[0]
                    if bank == "om84"
                    else drums(style, rng, cycle, fill)
                )
                if combined:
                    hits = [
                        *hits,
                        *(hit for other in combined for hit in drums(other, rng, cycle, fill)),
                    ]
                hits = models.variation(hits, model, cycle, meter, fill, b.get("section"))
                for t, n, v in hits:
                    shift = 0
                    panel = None
                    if bank == "om84" and not fill and start <= origin + t < bar_limit:
                        beat = origin + t
                        bpm = 60 / (24 * clock.gate(beat, 1 / 24))
                        panel = (style, bpm)
                        if native_timing:
                            ev.native_timing = True
                            shift = native84.offset(beat - launch, bpm)
                    percussion(origin + t, n, v, shift=shift, panel=panel)

        contact_times = {}
        for onset, until, held in spans:
            until = min(until, bar_limit)
            if not held or until <= onset:
                continue
            row = plate(held, tr, s.get("add9", "no3"))
            if onset < until:
                ev.harmony.append((onset, until - onset, row[:3], accent))
            for gesture_index, gesture in enumerate(sweeps):
                at, first, last, spread, vol = gesture[:5]
                if (
                    len(gesture) not in (5, 6)
                    or not 0 <= first <= 12
                    or not 0 <= last <= 12
                    or spread < 0
                    or at < 0
                    or at + spread >= meter
                ):
                    raise ValueError("Gesture falls outside the strumplate or bar")
                steps = abs(last - first)
                for j in range(steps + 1):
                    k = first + (j if last >= first else -j)
                    u = j / max(steps, 1)
                    when = start + at + spread * (0.62 * u + 0.38 * u**1.55)
                    if j not in (0, steps):
                        # A cue inside a sweep must not double or lose the crossing contact.
                        token = (gesture_index, j)
                        if token not in contact_times:
                            contact_times[token] = when + rng.uniform(-1, 1) * min(
                                0.008, spread / steps * 0.15
                            )
                        when = contact_times[token]
                    if when < onset or when >= until:
                        continue
                    vel = vol * accent * (1 - 0.24 * u) * rng.uniform(0.93, 1.04)
                    pan = -0.30 + 0.058 * k
                    length = (
                        gesture[5] if len(gesture) == 6 else min(0.95, max(0.29, end - when + 0.05))
                    )
                    ev.positions[clock.at(when), row[k]] = k
                    add(
                        "main",
                        when,
                        row[k],
                        length,
                        vel * cfg.get("main", 1),
                        main,
                        pan,
                        sus,
                    )
                    add("sub", when, row[k], length, vel * amount, sub, -pan + 0.10, sus)
            base = 33 + (row[0] - 33) % 12

            def comp(
                t,
                d,
                onset=onset,
                until=until,
                row=row,
                pad=pad,
                accent=accent,
                held=held,
                model=model,
            ):
                if onset <= t < until:
                    root, suffix = pitch(held)
                    quality = {"M7": "maj7", "maj": ""}.get(suffix, suffix)
                    ev.buttons[clock.at(t)] = f"{(root + tr) % 12}:{quality}"
                    for j, n in enumerate(row[:3]):
                        add(
                            "chord",
                            t,
                            n,
                            min(d, until - t),
                            pad * accent,
                            "chord",
                            (j - 1) * 0.30,
                        )

            if mode != "auto" or launch is None:
                comp(
                    onset,
                    until - onset if mode != "studio" else max(0.01, until - onset - 0.12),
                )
            for at, n, dur, v in b.get("bass", [[0, 0, 1.7, 0.67]] if mode == "studio" else []):
                if onset <= start + at < until:
                    add(
                        "bass",
                        start + at,
                        base + n if isinstance(n, int) else midi(n) + tr,
                        min(dur, until - start - at),
                        v * accent,
                        "bass",
                    )
            for cycle, origin in cycles:
                if mode != "auto":
                    continue
                if bank == "om84":
                    root, kind = pitch(held)
                    _, chords, bass = om84.pattern(
                        style, cycle, (root + tr) % 12, kind, compound=compound
                    )
                    for t, gate in chords:
                        comp(origin + t, gate)
                    if "bass" not in b:
                        for t, note, gate in bass:
                            tm = origin + t
                            if onset <= tm < until:
                                add(
                                    "bass",
                                    tm,
                                    note,
                                    min(gate, until - tm),
                                    cfg.get("bassLevel", 0.68 * pad / 0.26) * accent,
                                    "bass",
                                )
                else:
                    chords, bass = COMP[style]
                    if cfg.get("chordPlus"):
                        # Approximate the enhanced backing with short offbeat replies.
                        for beat in range(meter):
                            t = beat + (2 / 3 if style == "jazz" else 0.5)
                            if all(abs(hit - t) > 0.25 for hit in chords):
                                comp(origin + t, 0.20, pad=pad * 0.54)
                    for t in chords:
                        comp(origin + t, 0.40)
                    if "bass" not in b:
                        for t, interval in bass:
                            tm = origin + t
                            if onset <= tm < until:
                                if interval == 7 and held.endswith("dim"):
                                    interval = 6
                                elif interval == 7 and held.endswith("aug"):
                                    interval = 8
                                add(
                                    "bass",
                                    tm,
                                    base + interval,
                                    min(0.62, until - tm),
                                    cfg.get("bassLevel", 0.68) * accent,
                                    "bass",
                                )
        for h in b.get("hits", []):
            at, n, v = h[:3]
            if not 0 <= at < meter:
                raise ValueError("Attack falls outside the bar")
            if len(h) == 4 and launch is not None:
                for time in np.arange(at, min(meter, at + h[3]), 0.5):
                    percussion(start + time, n, v)
            else:
                percussion(start + at, n, v)
        if keyboard and off is not None and model == "om108":
            percussion(start + off, 39, 1)
        if stop:
            if launch is not None:
                ev.transport.append((clock.at(bar_limit), "stop"))
            launch = None
        if not hold or stop:
            held = None
        # Preserve the keyboard gestures separately. Local Omni 1 is last-note priority;
        # the hardware MIDI OUT still sends all physical notes.
        if (
            mode not in ("studio", "keyboard")
            and b.get("melody")
            and not (models.PANELS[model]["keyboard"] and memory)
        ):
            raise ValueError("Use studio mode to layer keyboard and strumplate")
        notes = []
        for ix, (at, n, dur, v) in enumerate(b.get("melody", [])):
            if models.PANELS[model]["keyboard"] and isinstance(n, str) and n.startswith("key:"):
                button = int(n[4:])
                if not 0 <= button <= 19:
                    raise ValueError("Use key:0 through key:19 for the chromatic keyboard")
                n = 60 + button
            note = midi(n) + cfg.get("octave", 0) * 12
            if not 0 <= at < meter or dur <= 0 or not 0 <= note <= 127:
                raise ValueError(("keyboard", at, n, dur))
            notes.append((start + at, start + at + dur, ix, note, v * accent))
            add("key", start + at, note, dur, v * accent, "raw", raw=True, sus=sus)
        primary = {"omni1": "steady", "omni2": "pulse"}.get(key, ALL_VOICES[key][0])
        extra = primary if key in ("omni1", "omni2") else ALL_VOICES[key][1]
        if model != "om108" and "keySub" not in cfg:
            extra = None
        for t, finish, ix, note, v in notes:
            add("key", t, note, finish - t, v, primary, 0.11, sus)
            n2 = note + 12 * (key in ("omni1", "omni2"))
            if n2 <= 127:
                add(
                    "keySub",
                    t,
                    n2,
                    finish - t,
                    v * cfg.get("keySub", 0.13),
                    extra,
                    -0.13,
                    sus,
                )
    total = clock.at(len(s["bars"]) * meter)
    duration = s.get("seconds", total + s.get("tail", 2.4))
    if launch is not None:
        ev.transport.append((min(total, duration), "stop"))
    if not ev or duration < 1 or max(e[1] for e in ev) >= duration:
        raise ValueError("Score is empty, shorter than one second, or ends before the last attack")

    def clip(data):
        result = []
        for part, at, n, d, v, sound, pan, sus in data:
            finish = min([at + d, duration] + [t for t in ev.stops if t > at])
            if finish > at:
                result.append((part, at, n, finish - at, v, sound, pan, sus))
        return sorted(result, key=lambda e: e[1])

    ev[:] = clip(ev)
    ev.raw = clip(ev.raw)
    # Use the main keyboard key to arbitrate both layers, even above the sub's range.
    mono = [e for e in ev if e[0] == "key" and e[5] == "steady"]
    if mono:
        aux = {(e[1], e[2] - 12): e for e in ev if e[0] == "keySub" and e[5] == "steady"}
        ev[:] = [e for e in ev if e[5] != "steady"]
        points = sorted({x for e in mono for x in (e[1], e[1] + e[3])})
        groups = []
        for a, z in pairwise(points):
            winner = next((e for e in reversed(mono) if e[1] <= a < e[1] + e[3]), None)
            if winner:
                if groups and groups[-1][0] is winner and groups[-1][2] == a:
                    groups[-1][2] = z
                else:
                    groups.append([winner, a, z])
        for win, a, z in groups:
            for e in (win, aux.get((win[1], win[2]))):
                if e:
                    ev.append((e[0], a, e[2], z - a, *e[4:]))
    ev.sort(key=lambda e: e[1])
    return ev, duration


PARTS = {
    "main": (0, 0.173),
    "sub": (3, 0.143),
    "chord": (1, 0.116),
    "bass": (2, 0.192),
    "key": (4, 0.194),
    "keySub": (5, 0.139),
    "drums": (9, 0.152),
}


def room(x, rng, wet):
    if not wet:
        return x
    send = x.mean(axis=1)
    t = np.arange(int(SR * 2.3)) / SR
    for ch in range(2):
        ir = rng.normal(size=t.size) * np.exp(-3.45 * t) * np.clip((t - 0.021) * 33, 0, 1)
        ir = signal.sosfilt(signal.butter(2, [260, 5500], "bandpass", fs=SR, output="sos"), ir)
        ir = ir / np.linalg.norm(ir) * 0.58
        for sec, g in [(0.019, 0.47), (0.038, 0.31), (0.071, 0.23), (0.129, 0.14)]:
            ir[round((sec + ch * 0.006) * SR)] += g
        x[:, ch] += wet * signal.oaconvolve(send, ir)[: len(x)]
    return x


def render(s, dest, mp3=False):
    ev, dur = arrange(s)
    if ev.drum_styles:
        print("OM-84 drum timing:", "native" if ev.native_timing else "grid")
    if s.get("sampleBank") not in (None, "builtin") or "samples" in s or "profile" in s:
        raise ValueError("External playback was retired. Remove sample and profile references.")
    a4 = s.get("a4", 440)
    if a4 not in range(434, 447):
        raise ValueError("a4 must be an integer from 434 to 446")
    rng = np.random.default_rng(s.get("seed", 84))
    x = np.zeros((round(dur * SR), 2))
    engine = s.get("engine", "v4")
    if engine not in ("v2", "v3", "v4"):
        raise ValueError("Choose v4 or legacy v2")
    modern = engine != "v2"
    synth = sample_bank.Bank(sys.modules[__name__], options=s.get("recipe")) if modern else None
    if synth:
        print("Native synthesis:", ", ".join(dict.fromkeys(ev.models)))
    elif s.get("recipe") or s.get("sampleBank"):
        raise ValueError("Use v4 for sound recipes")
    output = s.get("output", "studio")
    if output not in ("line", "studio", "speaker") or (not modern and output == "speaker"):
        raise ValueError("Use line, studio or speaker with v4")
    direct = output != "studio"
    if s.get("ir") is not None and output != "speaker":
        raise ValueError("--ir requires speaker output")
    amount = s.get("imperfection", 1)
    if not 0 <= amount <= 2:
        raise ValueError("Use imperfection 0..2")
    bar_times = [ev.tempo.at(i * meter_beats(s)) for i in range(len(ev.models))]
    buttons = s.get("buttonVoicing", s.get("recordedChords", True))
    groups = {}
    for part, at, n, _, _, name, *_ in ev:
        if part == "drums" and name == "om84":
            groups.setdefault(at, set()).add(n)
    round_robin = {}
    played = set()
    # Instant OFF and closed hi-hat choke must also silence long releases.
    hats = sorted(at for part, at, n, *_ in ev if part == "drums" and n == 42)
    vintage_hats = sorted(at for at, notes in groups.items() if 42 in notes or 49 in notes)
    for part, at, n, gate, v, name, pan, sus in ev:
        idx = round(at * SR)
        index = np.searchsorted(bar_times, at, side="right") - 1
        model = ev.models[index]
        vib = (
            s["bars"][index].get("vibrato", s.get("vibrato", 0))
            if part in ("main", "sub", "key", "keySub")
            else 0
        )
        if isinstance(vib, bool):
            vib = 12 if vib else 0
        key = ev.buttons.get(at)
        if part == "drums":
            if synth:
                ix = round_robin.get((name, n), 0)
                y = synth.hit(name, n, 0 if n == 49 and (at, n) in ev.drum_styles else ix)
                round_robin[name, n] = ix + 1
            else:
                y = drum(n, rng, name)
            if modern and name == "om84" and (at, n) in ev.drum_styles:
                style, bpm = ev.drum_styles[at, n]
                y = kit_sound.articulate(y, n, style, bpm, groups[at])
        elif synth:
            if part == "chord" and key and buttons:
                if at in played:
                    continue
                played.add(at)
                pan = 0
                bar = s["bars"][index]
                selector = ev.voices[index]
                drone = (
                    model in ("om150", "om250m", "om300")
                    and selector == "om84"
                    and bar.get("rhythm", s.get("rhythm", "off")) == "off"
                )
                if model == "om27" or drone:
                    root, quality = key.split(":")
                    notes = plate(NAMES[int(root)] + quality, 0, s.get("add9", "no3"))[:3]
                    y = (
                        sum(
                            models.divider(freq(note, a4), gate, 1, at, 0, 0, 1, held=True)
                            for note in notes
                        )
                        * 0.48
                    )
                else:
                    y = synth.button(key, gate, a4, s.get("add9", "no3"))
            else:
                y = synth.note(
                    name,
                    n,
                    gate,
                    sus,
                    a4,
                    at,
                    vib,
                    ev.positions.get((at, n), 0),
                    amount,
                )
        else:
            y = tone(name, n, min(gate, dur - at), sus, a4, at, vib)
        if modern:
            y = models.color(y, model, part)
        cuts = ev.stops
        if part == "drums" and n == 49 and name == "om84" and modern:
            cuts = cuts + vintage_hats
        if part == "drums" and n == 46:
            cuts = cuts + hats
        if part in ("key", "keySub") and name == "steady":
            cuts = cuts + [at + gate]
        limit = min((pos for pos in cuts if pos > at + 1e-8), default=dur)
        if limit < dur and at + len(y) / SR > limit:
            y = y[: max(1, round((limit - at) * SR))]
            fade = min(len(y), 192)
            y[-fade:] *= np.linspace(1, 0, fade)
        if direct:
            pan = 0
        y = y[: len(x) - idx] * v * PARTS[part][1]
        x[idx : idx + len(y)] += y[:, None] * np.sqrt([1 - pan, 1 + pan])
    if not direct:
        x = room(x, rng, s.get("room", 0.22))
    x = signal.sosfilt(signal.butter(2, 27, "highpass", fs=SR, output="sos"), x, axis=0)
    if modern:
        if direct:
            x = x[:, :1]
        # Leave headroom for coincident attacks before soft saturation.
        x *= 10 ** (-6 / 20)
        x = analog.output_stage(x, output == "speaker", s.get("ir"))
    end = min(len(x) // 2, max(240, round(SR * s.get("fade", 0.67))))
    x[-end:] *= np.cos(np.linspace(0, np.pi / 2, end))[:, None] ** 2
    if not modern:
        x = np.tanh(1.42 * x)
    meter = pyln.Meter(SR)
    lu = meter.integrated_loudness(x)
    if not np.isfinite(lu):
        raise ValueError("Audio level is too low to measure")
    gain = min(10 ** ((s.get("lufs", -16) - lu) / 20), 0.80 / np.abs(x).max())
    x *= gain
    dest.parent.mkdir(parents=True, exist_ok=True)
    if direct:
        x = x[:, 0]
    if direct and not modern:
        # Preserve the legacy waveform, report the loudness of the actual mono file.
        lu -= 10 * math.log10(2)
    save_midi(str(dest) + ".mid", ev, s, dur)
    sf.write(str(dest) + ".wav", x, SR, subtype="PCM_24")
    if mp3:
        sf.write(str(dest) + ".mp3", x, SR, compression_level=0.15)
    print(
        f"{dest}: {dur:.3f} s | {lu + 20 * math.log10(gain):.1f} LUFS | "
        f"{20 * math.log10(np.abs(x).max()):.2f} dBFS | {len(ev)} events"
    )


def audition():
    return {
        "bpm": 80,
        "pad": 0,
        "room": 0.065,
        "sub": 0.39,
        "sustain": 0.98,
        "tail": 0.55,
        "bars": [
            {
                "chord": "G",
                "voice": v,
                "bass": [],
                "sweeps": [
                    [0, 0, 5, 0.74, 0.84],
                    [1.52, 6, 4, 0.32, 0.72],
                    [2.25, 3, 3, 0, 0.8],
                ],
            }
            for v in VOICES
        ],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--score", type=Path)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--companions", action="store_true", help="List companion skill paths")
    p.add_argument(
        "--composer-dir",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help="Trusted companion checkout or skill, repeat for each",
    )
    group.add_argument("--tables", action="store_true")
    group.add_argument(
        "--models",
        action="store_true",
        help="Print supported instrument panels as JSON",
    )
    group.add_argument(
        "--make-bank",
        metavar="SET",
        help="Generate full, om84, buttons, drums, loops, a layer, or layer:note",
    )
    panel = p.add_mutually_exclusive_group()
    panel.add_argument(
        "--creative",
        dest="panel_only",
        action="store_false",
        help="Allow cross-model combinations for every bar of this render",
    )
    panel.add_argument(
        "--panel-only",
        dest="panel_only",
        action="store_true",
        help="Enforce each model's panel for every bar, overriding the score",
    )
    p.set_defaults(panel_only=None)
    p.add_argument("--recipe", type=Path, help="JSON controls for export or native rendering")
    p.add_argument("--bank", choices=["builtin"], help="Use the native synthesizer (default)")
    p.add_argument("--out", type=Path)
    p.add_argument("--mp3", action="store_true")
    p.add_argument(
        "--pedal-in",
        help="Record memory cues from this exact MIDI input before rendering",
    )
    p.add_argument("--pedal-cc", type=int, default=64)
    p.add_argument("--port", help="Transmit only to this exact MIDI output name")
    p.add_argument("--engine", choices=["v2", "v3", "v4"])
    p.add_argument("--output", choices=["line", "studio", "speaker"])
    p.add_argument("--ir", type=Path, help="Mono cabinet impulse response for speaker output")
    p.add_argument("--stock", action="store_true", help="Compatibility alias for grid timing")
    p.add_argument("--dry-midi", action="store_true")
    p.add_argument(
        "--stylophone-dir",
        type=Path,
        help="Trusted Stylophone Composer checkout or skill folder",
    )
    p.add_argument(
        "--stylophone-score",
        type=Path,
        help="Pair a second JSON score with this Omnichord score",
    )
    p.add_argument(
        "--export-stylophone",
        action="store_true",
        help="Write a plain Stylophone JSON to OUT.stylophone.json without rendering",
    )
    a = p.parse_args()
    if a.panel_only is not None and not (a.score or a.demo):
        p.error("Use --creative or --panel-only with --score or --demo")
    if a.stylophone_dir:
        a.composer_dir.append(f"stylophone={a.stylophone_dir}")
    if a.companions:
        import orchestra

        print(json.dumps(orchestra.locations(a.composer_dir), default=str, indent=2))
        sys.exit()
    if a.models:
        print(json.dumps(models.PANELS, indent=2))
        sys.exit()
    if not a.out:
        p.error("--out is required for rendering and export")
    recipe = json.loads(a.recipe.read_text(encoding="utf-8-sig")) if a.recipe else None
    if a.recipe and not (a.make_bank or a.score or a.demo):
        p.error("Use --recipe with --make-bank, --score or --demo")
    if a.make_bank:
        sample_bank.export(sys.modules[__name__], a.make_bank, a.out, recipe)
    elif a.tables:
        tables(a.out)
    else:
        score = audition() if a.demo else json.loads(a.score.read_text(encoding="utf-8-sig"))
        if a.panel_only is not None:
            # CLI overrides affect this invocation only. The source JSON stays unchanged.
            score["panelOnly"] = a.panel_only
            for bar in score["bars"]:
                bar.pop("panelOnly", None)
        if "ensemble" not in score and a.composer_dir and not a.stylophone_dir:
            p.error("Use --composer-dir with an ensemble score or --companions")
        if "ensemble" in score and (
            a.pedal_in or a.port or a.dry_midi or a.ir or a.export_stylophone
        ):
            p.error("Use offline ensemble output without live MIDI, IR or score-only export")
        if a.pedal_in:
            import pedal

            score = pedal.record(score, a.pedal_in, a.pedal_cc, Path(str(a.out) + ".pedal.json"))
        if a.bank:
            score["sampleBank"] = a.bank
        if recipe is not None:
            score["recipe"] = recipe
        if a.engine:
            score["engine"] = a.engine
        if a.output:
            score["output"] = a.output
        if a.ir:
            score["ir"] = analog.read_ir(a.ir)
        if a.stock:
            score["rhythmTiming"] = "grid"
        if a.stylophone_score:
            if "stylophone" in score:
                p.error("Choose either an embedded stylophone part or --stylophone-score")
            score["stylophone"] = json.loads(a.stylophone_score.read_text(encoding="utf-8-sig"))
            companion = a.stylophone_score.with_suffix(".tempo.json")
            if companion.exists():
                grid = json.loads(companion.read_text(encoding="utf-8-sig"))
                if len(grid["bars"]) != len(score["bars"]) or grid.get("meter", 4) != score.get(
                    "meter", 4
                ):
                    p.error("The partner timing file uses a different bar count or meter")
                for k in ("bpm", "seconds"):
                    score["stylophone"].pop(k, None)
                if "tempoMap" not in score and not any(
                    "bpm" in bar or "endBpm" in bar for bar in score["bars"]
                ):
                    score.update({k: grid[k] for k in ("bpm", "seconds", "tempoMap")})
                    for bar, point in zip(score["bars"], grid["bars"]):
                        bar.update({k: point[k] for k in ("bpm", "endBpm") if k in point})
        try:
            if "ensemble" in score:
                import orchestra

                orchestra.render_group(score, a.out, a.mp3, a.composer_dir, arrange, render)
            elif "stylophone" in score:
                from duet import render_duet

                if a.port or a.dry_midi:
                    p.error("Duets export MIDI files only. Use a solo score for live MIDI.")
                export = Path(str(a.out) + ".stylophone.json") if a.export_stylophone else None
                render_duet(score, a.out, a.mp3, a.stylophone_dir, arrange, render, export)
            else:
                if a.export_stylophone or a.stylophone_dir or "duetMix" in score:
                    p.error("A duet requires a stylophone block or --stylophone-score")
                render(score, a.out, a.mp3)
        except (ValueError, FileNotFoundError, FileExistsError) as exc:
            p.error(str(exc))
        if a.dry_midi or a.port:
            ev, duration = arrange(score)
            stream = live_messages(ev, score, duration)
            if a.dry_midi:
                Path(str(a.out) + ".midi.txt").write_text(
                    "".join(f"{t:.6f} {msg}\n" for t, msg in stream), encoding="utf8"
                )
            elif a.port:
                transmit(stream, a.port)
