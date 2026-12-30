"""Render the whole instrument from original equations and play exported 48 kHz WAVs."""

import json
from pathlib import Path

import numpy as np
import percussion
import soundfile as sf
from rhythm import DRUMS, SR
from scipy import signal

TAU = 2 * np.pi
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
    "tremoloHz": 5.6,
    "tremoloDepth": 0.38,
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


def electronic(name, n, gate, sus, a4, start, vib, cfg):
    """Asymmetric divider with an adjustable harmonic rolloff and analog amplitude envelope."""
    f = a4 * 2 ** ((n - 69) / 12)
    attack, decay, release, even, cutoff = {
        "pulse": (0.0036, 0.75, 0.17, 0.63, 1260),
        "trem": (0.0043, 0.80, 0.17, 0.64, 1190),
        "steady": (0.0025, 0, 0.05, 0.40, 870),
        "bass": (0.007, 0.185, 0.073, 0.16, 150),
        "chord": (0.009, 0, 0.082, 0.34, 980),
    }[name]
    attack *= cfg["attack"]
    release *= sus
    decay *= sus * cfg["decay"]
    cutoff *= cfg["brightness"]
    t = np.arange(round(SR * (gate + min(4.0, release * 7.5)))) / SR
    phase = TAU * f * t
    if vib:
        phase += f * (2 ** (vib / 1200) - 1) / 5.1 * np.sin(TAU * 5.1 * (t + start))
    y = np.zeros_like(t)
    for h in range(1, min(33, 1 + int(0.45 * SR / f))):
        # Odd harmonics carry the body, asymmetric switching adds even harmonics.
        gain = (1.0 if h % 2 else even) / h
        gain *= np.sqrt((1 + (f / cutoff) ** 2) / (1 + (h * f / cutoff) ** 2))
        gain /= np.sqrt((1 + (h * f / 4400) ** 4) / (1 + (f / 4400) ** 4))
        y += gain * np.sin(phase * h - 0.45 * np.arctan(h * f / cutoff))
    env = -np.expm1(-t / attack) * np.exp(-np.maximum(0, t - gate) / release)
    if decay:
        env *= np.exp(-t / decay)
    if name == "trem":
        depth = cfg["tremoloDepth"]
        env *= 1 - depth + depth * np.sin(TAU * cfg["tremoloHz"] * (start + t))
    return y * env * min(1.0, (740 / f) ** 0.47)


class Bank:
    """A small recipe is a playable bank. Optional WAVs override individual entries."""

    def __init__(self, engine, folder=None, options=None):
        self.engine = engine
        self.folder = Path(folder) if folder else None
        self.levels = {}
        if self.folder:
            data = json.loads((self.folder / "bank.json").read_text(encoding="utf8"))
            if data.get("format") != "omnichord-synth-1":
                raise ValueError("Expected a generated bank.json")
            options = data["recipe"]
            self.levels = data["levels"]
        self.cfg = settings(options)
        self.voices = sorted(set(engine.BANK) | set(CORE) | {"fm"})
        self.cache = {}

    def read(self, key):
        if key not in self.levels:
            return None
        path = self.folder / (key + ".wav")
        if path.is_symlink() or not path.resolve().is_relative_to(self.folder.resolve()):
            raise ValueError("Sample path must stay inside its bank")
        with sf.SoundFile(path) as wav:
            if wav.channels != 1 or wav.samplerate != SR or not 64 <= len(wav) <= 12 * SR:
                raise ValueError(f"Unexpected WAV for {key}")
            x = wav.read()
        level = self.levels[key]
        if not np.isfinite(x).all() or not 0 < level <= 32:
            raise ValueError(f"Invalid audio or level for {key}")
        return x * level

    def clip(self, key, gate, release):
        if gate > self.cfg["gate"]:
            return None
        x = self.read(key)
        if x is None:
            return None
        t = np.arange(len(x)) / SR
        x *= np.exp(-np.maximum(t - gate, 0) / release)
        return x

    def note(self, name, n, gate, sus=1.0, a4=440, start=0, vib=0):
        if name not in self.voices or not 0 <= n <= 127:
            raise ValueError(f"Unsupported layer or MIDI note {name} {n}")
        if self.folder and a4 == 440 and not vib:
            x = self.clip(
                f"{name}_{n}",
                gate,
                {"bass": 0.073, "steady": 0.05, "chord": 0.082}.get(name, 0.17) * sus,
            )
            if x is not None:
                t = np.arange(len(x)) / SR
                if name in ("pulse", "trem", "bass") and sus != 1:
                    tau = {"pulse": 0.75, "trem": 0.8, "bass": 0.185}[name] * self.cfg["decay"]
                    x *= np.exp(np.clip(t * (1 - 1 / sus) / tau, -20, 2))
                if name == "trem" and start:
                    phase = TAU * self.cfg["tremoloHz"]
                    depth = self.cfg["tremoloDepth"]
                    x *= (1 - depth + depth * np.sin(phase * (t + start))) / (
                        1 - depth + depth * np.sin(phase * t)
                    )
                return x
        if name in CORE:
            return electronic(name, n, gate, sus, a4, start, vib, self.cfg)
        y = self.engine.tone(name, n, gate, sus * self.cfg["decay"], a4, start, None, vib, True)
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
        if self.folder and a4 == 440 and (quality != "add9" or add9 == "no3"):
            x = self.clip(f"button_{pc:02}_{quality or 'major'}", gate, 0.082)
            if x is not None:
                return x
        row = self.engine.plate(self.engine.NAMES[pc] + quality, 0, add9)[:3]
        y = sum(self.note("chord", n, gate, a4=a4) for n in row)
        y += 0.80 * self.note("chord", row[0] - 12, gate, a4=a4)
        return y * 0.78

    def hit(self, kit, n, index=0):
        i = index % (percussion.VARIANTS.get(n, 1) if kit == "om84" else 1)
        key = f"{kit}_{n}_{i}"
        if key not in self.cache:
            x = self.read(key)
            if x is None:
                x = percussion.make_hit(
                    n, kit, i, self.cfg["seed"], self.cfg["brightness"], self.cfg["decay"]
                )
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
                    yield f"button_{pc:02}_{kind or 'major'}", self.button(f"{pc}:{kind}", gate)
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
                score["_bank"] = bank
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
    manifest = {"format": "omnichord-synth-1", "recipe": bank.cfg, "levels": levels}
    (dest / "bank.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
    print("Created", len(levels), "synthesized WAV samples in", dest)
