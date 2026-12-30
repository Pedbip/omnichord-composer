"""Render the whole instrument from original equations and export 48 kHz WAVs."""

import json
from pathlib import Path

import models
import native84
import numpy as np
import percussion
import soundfile as sf
from rhythm import DRUMS, SR
from scipy import signal

CORE = {
    "pulse": (54, 113),
    "trem": (54, 113),
    "steady": (48, 79),
    "bass": (36, 54),
    "chord": (48, 77),
}
DEFAULTS = {
    "seed": 84,
    "brightness": 1.0,
    "decay": 1.0,
    "attack": 1.0,
    "tremoloHz": 5.1,
    "tremoloDepth": 0.36,
    "gate": 1.6,
}
LIMITS = {
    "brightness": (0.65, 1.35),
    "decay": (0.45, 2.0),
    "attack": (0.4, 3.0),
    "tremoloHz": (1.0, 12.0),
    "tremoloDepth": (0.0, 0.49),
    "gate": (0.25, 6.0),
}


def settings(options=None):
    cfg = {**DEFAULTS, **(options or {})}
    if (
        cfg.keys() != DEFAULTS.keys()
        or type(cfg["seed"]) is not int
        or not 0 <= cfg["seed"] < 2**32
    ):
        raise ValueError("Unknown bank control or invalid seed")
    for key, (lo, hi) in LIMITS.items():
        if type(cfg[key]) not in (float, int) or not lo <= cfg[key] <= hi:
            raise ValueError(f"{key} must be between {lo} and {hi}")
    return cfg


class Bank:
    """One procedural source for both live rendering and optional exports."""

    def __init__(self, engine, options=None):
        self.engine = engine
        self.cfg = settings(options)
        self.voices = sorted(set(engine.BANK) | set(CORE) | {"fm"})
        self.cache = {}

    def note(self, name, n, gate, sus=1.0, a4=440, start=0, vib=0, contact=0, drift=1):
        if name not in self.voices or not 0 <= n <= 127:
            raise ValueError(f"Unsupported layer or MIDI note {name} {n}")
        if name in native84.VOICES:
            return native84.electronic(name, n, gate, sus, a4, start, vib, self.cfg, drift)
        if name == "chord":
            return native84.chord([n], gate, a4, self.cfg, False)
        if name == "harp27":
            return models.divider(
                self.engine.freq(n, a4),
                gate,
                sus * self.cfg["decay"],
                start,
                contact,
                vib,
                self.cfg["brightness"],
            )
        y = self.engine.tone(name, n, gate, sus * self.cfg["decay"], a4, start, vib)
        if self.cfg["brightness"] != 1:
            y = signal.sosfilt(
                signal.butter(2, 8000 * self.cfg["brightness"], fs=SR, output="sos"), y
            )
        return y

    def button(self, key, gate, a4=440, add9="no3"):
        root, quality = key.split(":")
        pc = int(root)
        if not 0 <= pc < 12 or quality not in self.engine.SHAPES:
            raise ValueError("Invalid button")
        row = self.engine.plate(self.engine.NAMES[pc] + quality, 0, add9)[:3]
        return native84.chord(row, gate, a4, self.cfg)

    def hit(self, kit, n, index=0):
        i = index % (percussion.VARIANTS.get(n, 1) if kit == "om84" else 1)
        key = (kit, n, i)
        if key not in self.cache:
            x = percussion.make_hit(
                n, kit, i, self.cfg["seed"], self.cfg["brightness"], self.cfg["decay"]
            )
            if kit == "om84":
                x = native84.color_hit(n, x)
            self.cache[key] = x
        return self.cache[key].copy()

    def entries(self, selection):
        gate = self.cfg["gate"]
        if ":" in selection:
            layer, value = selection.split(":", 1)
            if layer == "button":
                root, kind = self.engine.pitch(value)
                kind = {"M7": "maj7", "maj": ""}.get(kind, kind)
                key = f"{root % 12}:{kind}"
                yield f"button_{root % 12:02}_{kind or 'major'}", self.button(key, gate)
            elif layer in ("om84", "om108"):
                n = int(value)
                if n not in DRUMS:
                    raise ValueError("Unknown drum")
                yield f"{layer}_{n}_0", self.hit(layer, n)
            else:
                n = int(value) if value.isdecimal() else self.engine.midi(value)
                yield f"{layer}_{n}", self.note(layer, n, gate)
            return
        if selection not in ("full", "om84", "buttons", "drums", *self.voices):
            raise ValueError("Use full, om84, buttons, drums, a layer, or a single layer:note")
        for name in self.voices:
            if selection not in ("full", name) and not (selection == "om84" and name in CORE):
                continue
            lo, hi = CORE.get(name, (48, 113))
            for n in range(lo, hi + 1):
                yield f"{name}_{n}", self.note(name, n, gate)
        if selection in ("om84", "full", "buttons"):
            for pc in range(12):
                for kind in self.engine.SHAPES:
                    if selection == "om84" and kind in ("sus4", "add9"):
                        continue
                    yield (
                        f"button_{pc:02}_{kind or 'major'}",
                        self.button(f"{pc}:{kind}", gate),
                    )
        if selection in ("om84", "full", "drums"):
            for kit in ("om84",) if selection == "om84" else ("om84", "om108"):
                for n in DRUMS:
                    for i in range(percussion.VARIANTS.get(n, 1) if kit == "om84" else 1):
                        yield f"{kit}_{n}_{i}", self.hit(kit, n, i)


def export(engine, selection, dest, options=None):
    bank = Bank(engine, options=options)
    dest = Path(dest)
    if dest.exists():
        raise FileExistsError("Choose an unused bank directory")
    if selection == "loops":
        from compare_rhythms import drum_score
        from om84 import PATTERNS

        dest.mkdir(parents=True, exist_ok=False)
        for style in PATTERNS:
            for bpm in (75, 98, 127, 142, 186):
                score = drum_score(style, bpm, 1, True)
                score["recipe"] = bank.cfg
                score["rhythmTiming"] = "grid"
                engine.render(score, dest / f"{style}-{bpm}bpm")
        return
    levels = {}
    for key, y in bank.entries(selection):
        peak = float(np.max(abs(y)))
        if not np.isfinite(peak) or peak < 1e-6:
            raise ValueError(f"Silent or invalid sample {key}")
        if not levels:
            dest.mkdir(parents=True, exist_ok=False)
        levels[key] = peak / 0.88
        y = y / levels[key]
        y[-96:] *= np.linspace(1, 0, 96)
        sf.write(dest / (key + ".wav"), y, SR, subtype="PCM_24")
    manifest = {"format": "omnichord-synth-2", "recipe": bank.cfg, "levels": levels}
    (dest / "bank.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
    print("Created", len(levels), "synthesized WAV samples in", dest)
