"""Documented OM panels and explicitly approximate sound families. See references/models.md."""

import numpy as np
from scipy import signal

ROOTS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
BASIC = ["", "m", "7"]
CLASSIC = BASIC + ["maj7", "m7", "aug", "dim"]
PANEL = [
    "rock1",
    "rock2",
    "disco",
    "latin",
    "country",
    "march",
    "tango",
    "blues",
    "swing",
    "waltz",
]
EARLY = [
    "guitar",
    "piano",
    "banjo",
    "jazzorgan",
    "flute",
    "organ",
    "chimes",
    "brass",
    "vibes",
    "synth",
]
EIGHTIES = [
    "rock1",
    "rock2",
    "disco",
    "blues",
    "march",
    "country",
    "latin",
    "bossanova",
    "swing",
    "waltz",
]
LATE = [
    "om84",
    "guitar",
    "harp",
    "banjo",
    "strings",
    "piano",
    "organ",
    "celeste",
    "marimba",
    "steeldrum",
]
NINETIES = [
    "rock1",
    "rock2",
    "rock3",
    "march",
    "jazz",
    "country",
    "bluegrass",
    "bossanova",
    "samba",
    "waltz",
]
MODERN = [
    "omni1",
    "omni2",
    "harp",
    "celeste",
    "piano",
    "guitar",
    "fm",
    "organ",
    "vibes",
    "banjo",
]
NEW = [
    "rock1",
    "rock2",
    "slowrock",
    "country",
    "swing",
    "disco",
    "hiphop",
    "funk",
    "bossanova",
    "waltz",
]


def panel(
    family,
    voices,
    rhythms,
    memory=0,
    keyboard=False,
    midi=False,
    roots=ROOTS,
    qualities=CLASSIC,
):
    return {
        "family": family,
        "voices": voices,
        "rhythms": rhythms,
        "memory": memory,
        "keyboard": keyboard,
        "midiOut": midi,
        "roots": roots,
        "qualities": qualities,
        "chords": len(roots) * len(qualities),
    }


PANELS = {
    "om27": panel(
        "divider",
        ["om27"],
        ["rock1", "waltz", "slowrock", "latin", "foxtrot", "swing"],
        roots=["D#", "A#", "F", "C", "G", "D", "A", "E", "B"],
        qualities=BASIC,
    ),
    "om36": panel("single", ["om84"], PANEL),
    "om84": panel("dual", ["om84"], PANEL, 51, True),
    "om100": panel("digital89", EARLY, EIGHTIES),
    "om200m": panel("digital89", EARLY, EIGHTIES, 80, True, True),
    "om150": panel("digital93", LATE, NINETIES),
    "om250m": panel("digital93", LATE, NINETIES, 120, True, True),
    "om300": panel("digital96", LATE, NINETIES, 120, True, True),
    "om108": panel("hybrid", MODERN, NEW, 0, True, True, qualities=CLASSIC + ["sus4", "add9"]),
}
MELODY = [
    "organ",
    "banjo",
    "trumpet",
    "harmonica",
    "piano",
    "electricbass",
    "humanvoice",
    "vibes",
    "flute",
    "steeldrum",
]
for model, choices in {
    "om84": ["omni1"],
    "om200m": EARLY,
    "om250m": MELODY + ["marimba", "calliope"],
    "om300": MELODY + ["marimba", "calliope"],
    "om108": MODERN,
}.items():
    PANELS[model]["keyboardVoices"] = choices
for model in ("om250m", "om300"):
    # Playing instructions and spec table disagree on keys eight and nine.
    PANELS[model]["pairs"] = {
        **dict(zip(MELODY, LATE)),
        "marimba": "celeste",
        "calliope": "marimba",
    }
PANELS["om200m"]["pairs"] = dict(zip(EARLY, EARLY))
for name, spec in PANELS.items():
    spec["chordPlus"] = name in ("om150", "om250m", "om300")
    spec["introEnding"] = name in ("om250m", "om300")


class PanelError(ValueError):
    """The requested combination is outside this instrument's panel."""


def panel_only(cfg):
    enabled = cfg.get("panelOnly", True)
    if not isinstance(enabled, bool):
        raise TypeError("panelOnly must be a JSON boolean (true or false)")
    return enabled


def selectors(model, cfg):
    pairs = PANELS[model].get("pairs", {})
    selected = cfg.get("key")
    if selected in pairs and ("voice" not in cfg or panel_only(cfg)):
        if cfg.get("voice", pairs[selected]) != pairs[selected]:
            raise PanelError(f"{model} pairs {selected} with {pairs[selected]}")
        cfg["voice"] = pairs[selected]
    elif pairs and "key" not in cfg and (panel_only(cfg) or cfg.get("voice") in pairs.values()):
        cfg["key"] = next((k for k, v in pairs.items() if v == cfg.get("voice")), next(iter(pairs)))


DEFAULTS = {
    k: (v["voices"][0], "om84" if k in ("om27", "om36", "om84") else "om108")
    for k, v in PANELS.items()
}


def model_id(label):
    model = str(label).lower().replace("-", "")
    if model not in PANELS:
        raise ValueError(f"Unknown Omnichord {label}. Choose from {', '.join(PANELS)}")
    return model


def validate(model, cfg, memory, chords, pitch):
    spec = PANELS[model]
    if cfg.get("chordPlus") and (
        not spec["chordPlus"]
        or cfg.get("mode") != "auto"
        or cfg.get("rhythm", "off") == "off"
        or cfg.get("rhythmBank") == "om84"
    ):
        raise ValueError("Chord-Plus requires auto rhythm on OM-150, OM-250M or OM-300")
    if spec["memory"] and len(memory) > spec["memory"]:
        raise ValueError(f"{model} memory holds {spec['memory']} entries")
    if not panel_only(cfg):
        return
    if memory and not spec["memory"]:
        raise PanelError(f"{model} has no programmable chord memory")
    if cfg.get("voice", spec["voices"][0]) not in spec["voices"]:
        raise PanelError(f"{model} voice choices: {spec['voices']}")
    if cfg.get("rhythm", "off") not in ("off", *spec["rhythms"]):
        raise PanelError(f"{model} rhythm choices: {spec['rhythms']}")
    if (cfg.get("mode") == "keyboard" or cfg.get("melody")) and not spec["keyboard"]:
        raise PanelError(f"{model} has no melody keyboard")
    if "key" in cfg and cfg["key"] not in spec.get("keyboardVoices", ()):
        raise PanelError(f"{model} keyboard choices: {spec.get('keyboardVoices', [])}")
    if cfg.get("transpose") and not spec["keyboard"]:
        raise PanelError(f"{model} has no panel transposition")
    for chord in chords:
        if not chord or chord == "-":
            continue
        root, suffix = pitch(chord)
        suffix = {"M7": "maj7", "maj": ""}.get(suffix, suffix)
        if ROOTS[root % 12] not in spec["roots"] or suffix not in spec["qualities"]:
            raise PanelError(f"{chord} is outside the {model} chord panel")


def color(x, model, part):
    """Estimated bandwidth of the different instrument families, before the output stage."""
    family = PANELS[model]["family"]
    if family == "divider":
        cutoff = 6100 if part == "drums" else 3200
    elif family in ("digital89", "digital93", "digital96"):
        # Reconstruction filters for three generations. The 300 adds a brighter presence band.
        cutoff = {"digital89": 6900, "digital93": 9600, "digital96": 11700}[family]
        if part == "bass":
            cutoff = 1800
        elif family == "digital96":
            x = x + 0.18 * signal.sosfilt(
                signal.butter(1, 1600, fs=48000, btype="highpass", output="sos"), x
            )
    else:
        return x
    return signal.sosfilt(signal.butter(2, cutoff, fs=48000, output="sos"), x)


def divider(f, gate, sus, start, contact, vib, brightness, held=False):
    """OM-27 octave dividers with a common oscillator and contact resistor groups."""
    t = np.arange(round(48000 * (gate + min(4.5, 1.25 * sus)))) / 48000
    phase = 2 * np.pi * f * (start + t)
    if vib:
        phase += f * (2 ** (vib / 1200) - 1) / 5.1 * np.sin(2 * np.pi * 5.1 * (start + t))
    r = ((33,) * 4 + (24,) * 3 + (18,) * 3 + (10,) * 3)[contact]
    y = np.zeros_like(t)
    for h in range(1, min(50, int(21600 / f) + 1), 2):
        y += np.sin(phase * h) / h
    env = -np.expm1(-t / 0.0024) * np.exp(
        (-t / (0.56 * sus) if not held else 0) - np.maximum(t - gate, 0) / (0.16 * sus)
    )
    return (
        signal.sosfilt(signal.butter(1, 2100 * brightness, fs=48000, output="sos"), y * env)
        * (33 / r) ** 0.38
    )


def variation(hits, model, cycle, meter, fill, section):
    """Approximate family-specific drum articulations and optional late-panel bookends."""
    if model == "om27":
        # Analog oscillators and noise gates instead of modern tom or shaker layers.
        lanes = {39: 38, 41: 36, 45: 36, 46: 49, 48: 38, 54: 42, 62: 37, 70: 42, 75: 37}
        merged = {}
        for t, n, v in hits:
            key = (t, lanes.get(n, n))
            merged[key] = max(v, merged.get(key, 0))
        return [(t, n, v) for (t, n), v in merged.items()]
    if section:
        if model not in ("om250m", "om300") or section not in ("intro", "ending"):
            raise ValueError("Use intro or ending with OM-250M or OM-300")
        if section == "intro":
            return [(0, 36, 0.88), (0.5, 42, 0.42), (1, 38, 0.65), (1.5, 42, 0.42)] + [
                (meter - 1 + j / 4, n, 0.58 + j * 0.08) for j, n in enumerate((38, 48, 45, 41))
            ]
        return [
            (0, 36, 0.94),
            (0.5, 38, 0.55),
            (1, 45, 0.62),
            (1.5, 41, 0.68),
            (2, 36, 0.92),
            (2, 49, 0.48),
        ]
    if model == "om300" and cycle % 2 and not fill:
        return [*hits, (meter - 0.25, 38, 0.24)]
    return hits
