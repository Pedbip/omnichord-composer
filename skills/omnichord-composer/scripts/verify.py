"""Run python scripts/verify.py OUTPUT_DIRECTORY."""

import csv
import itertools
import json
import math
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import mido
import numpy as np
import omni as o
import soundfile as sf
from calibrate import measure

sk = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
roots = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
# Pitch classes independent of gesture order. Check the estimated add9 voicing separately.
intervals = {
    "": {0, 4, 7},
    "m": {0, 3, 7},
    "7": {0, 4, 10},
    "maj7": {0, 4, 11},
    "m7": {0, 3, 10},
    "dim": {0, 3, 9},
    "aug": {0, 4, 8},
    "sus4": {0, 5, 7},
    "add9": {0, 2, 7},
}


def table(name):
    with (sk / "references" / name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


freqs = table("frequencies.csv")
assert len(freqs) == 128
for n, f in enumerate(freqs):
    assert int(f["MIDI"]) == n and o.midi(f["note"]) == n
    for ref in range(434, 447):
        expected = ref * math.pow(math.pow(2, 1 / 12), n - 69)
        assert abs(float(f[f"A4_{ref}_Hz"]) - expected) < 0.0000051
        assert math.isclose(expected, o.freq(n, ref))
print("frequency values verified", len(freqs) * 13)
rows = defaultdict(list)
for item in table("strumplate.csv"):
    n = int(item["MIDI"])
    assert item["note"] == o.label(n) and abs(float(item["Hz_A440"]) - o.freq(n)) < 0.0000051
    assert int(item["position_0_12"]) == len(rows[item["chord"]])
    rows[item["chord"]].append(n)
assert len(rows) == 108
assert o.plate("C") == [60, 64, 55, 72, 76, 67, 84, 88, 79, 96, 100, 91, 108]
assert o.plate("G") == [55, 59, 62, 67, 71, 74, 79, 83, 86, 91, 95, 98, 103]
assert sorted(o.plate("Cdim")[:3]) == [57, 60, 63]
arr = []
ranges = set()
names = []
different = []
with (out / "verified-chords.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(
        [
            "Chord",
            "Positions tested",
            "Voicing check",
            "Notes in strum order",
            "MIDI notes",
            "MIDI round trip",
            "Transpositions tested",
        ]
    )
    for pc, root in enumerate(roots):
        for kind, expected in intervals.items():
            name = root + kind
            notes = o.plate(name)
            assert len(notes) == 13 and notes == rows[name]
            assert all(54 <= x <= 65 for x in notes[:3])
            assert notes[0] % 12 == pc and all(b - a == 12 for a, b in zip(notes, notes[3:]))
            observed = {(n - pc) % 12 for n in notes}
            if observed != expected:
                different.append(name)
            assert observed == expected
            ranges.update(notes)
            names.append(name)
            score = {
                "bpm": 120,
                "bars": [
                    {
                        "chord": name,
                        "sweeps": [[0, 0, 12, 1.6, 0.8], [2, 12, 0, 1.6, 0.8]],
                    }
                ],
            }
            for tr in range(-6, 7):
                events, dur = o.arrange(dict(score, transpose=tr))
                expected_run = [n + tr for n in notes + notes[::-1]]
                for part in ("main", "sub"):
                    assert [e[2] for e in events if e[0] == part] == expected_run
                assert [e[2] for e in events if e[0] == "chord"] == expected_run[:3]
                if tr == 0:
                    with tempfile.TemporaryDirectory() as d:
                        path = Path(d) / "test.mid"
                        o.save_midi(path, events, score, dur)
                        mf = mido.MidiFile(path)
                    for ch in [0, 3]:
                        assert [
                            m.note
                            for m in mf
                            if m.type == "note_on" and m.velocity and m.channel == ch
                        ] == expected_run
            status = (
                "Pitch classes match"
                if kind != "add9"
                else "Estimated no3 order. Verify on a physical instrument."
            )
            w.writerow(
                [
                    name,
                    13,
                    status,
                    " ".join(map(o.label, notes)),
                    " ".join(map(str, notes)),
                    "OK",
                    13,
                ]
            )
print(
    "chords",
    len(names),
    "positions",
    sum(map(len, rows.values())),
    "notes",
    min(ranges),
    max(ranges),
    len(ranges),
    "reported differences",
    different,
)
assert ranges == set(range(54, 114))
all_drums = set()
for style in o.BEATS:
    events, _ = o.arrange({"bars": [{"rhythm": style}], "meter": 3 if style == "waltz" else 4})
    all_drums.update(e[2] for e in events if e[0] == "drums")
print("rhythms", len(o.BEATS), "drum notes in basic patterns", sorted(all_drums))
for key in o.VOICES:
    errors = []
    for n in range(128):
        try:
            events, _ = o.arrange({"key": key, "bars": [{"melody": [[0, n, 0.7, 0.75]]}]})
            assert n in [e[2] for e in events if e[0] == "key"]
        except ValueError:
            errors.append(n)
    assert not errors, (key, errors)
    print(key, "128 notes accepted")
for key in ["omni1", "omni2"]:
    try:
        o.arrange({"key": key, "keySub": 0, "bars": [{"melody": [[0, 116, 0.6, 0.7]]}]})
    except ValueError as err:
        raise AssertionError("muted secondary voice") from err
count = 0
for pair in o.VOICES.values():
    for layer in pair[:2]:
        for n in sorted(ranges):
            y = o.tone(layer, n, 0.08, 0.2, 440, 0)
            assert np.all(np.isfinite(y)) and np.max(abs(y)) > 1e-6
            count += 1
print(
    count,
    "finite, non-silent strumplate signals. This check does not measure hardware fidelity.",
)


for n in [36, 37, 38, 39, 41, 42, 45, 46, 48, 49, 54, 62, 70, 75]:
    samples = [o.drum(n, np.random.default_rng(1), kit) for kit in ("om84", "om108")]
    assert not np.array_equal(*samples)
    assert all(np.isfinite(y).all() and max(abs(y)) > 0.01 for y in samples)
assert len(o.DRUMS) == 14
for model in o.MODEL_DEFAULTS:
    assert o.arrange({"model": model, "bars": [{"chord": "Dm"}]})[0]
for name, (main, sub, pg) in o.LEGACY.items():
    assert np.max(abs(o.tone(main, 69, 0.1, 0.3, 440, 0))) > 0.01
assert o.plate("Cadd9")[:3] == [60, 62, 55]
assert o.plate("Cadd9", add9="no5")[:3] == [60, 64, 62]
assert o.plate("D♭maj7") == o.plate("C#maj7")
panel = json.loads((sk / "assets/panel.json").read_text(encoding="utf-8-sig"))
ev, dur = o.arrange(panel)
assert min(x[1] for x in ev if x[0] == "drums") == 0.30
assert any(x[0] == "chord" and 2.4 <= x[1] < 4.8 for x in ev)
assert ev.stops == [0.6 * 11.2]
assert not any(x[1] < ev.stops[0] and x[1] + x[3] > ev.stops[0] + 1e-6 for x in ev)
assert [x[2] for x in ev if x[0] == "key"][:3] == [67, 70, 67]
assert [x[2] for x in ev.raw][:2] == [67, 70]
for preset, channels in [
    (1, {1, 2, 3}),
    (2, {1, 2, 3, 4}),
    (3, {1, 2, 3, 4, 10}),
    (4, {1}),
]:
    conf = dict(panel, preset=preset)
    stream = o.live_messages(ev, conf, dur)
    assert {msg.channel + 1 for _, msg in stream if msg.type == "note_on"} == channels
    assert {msg.control for _, msg in stream if msg.type == "control_change"} == {
        7,
        72,
        75,
    }
    assert sum(msg.type == "clock" for _, msg in stream) == (0 if preset == 4 else 480)
    assert sum(msg.type == "start" for _, msg in stream) == (0 if preset == 4 else 1)
    assert sum(msg.type == "stop" for _, msg in stream) == (0 if preset == 4 else 1)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "test.mid"
        o.save_midi(path, ev, conf, dur)
        mf = mido.MidiFile(path)
        assert {m.channel + 1 for m in mf if m.type == "note_on"} == channels
        assert not any(m.type == "program_change" for m in mf)
        active = set()
        for m in mf:
            if m.type == "note_on":
                active.add((m.channel, m.note))
            if m.type == "note_off":
                active.remove((m.channel, m.note))
        assert not active
with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "pulse_69.wav"
    t = np.arange(o.SR * 2) / o.SR
    x = (
        (0.48 * np.sin(2 * np.pi * 440 * t) + 0.12 * np.sin(2 * np.pi * 880 * t))
        * (1 - np.exp(-t / 0.009))
        * np.exp(-t / 0.7)
    )
    sf.write(path, x, o.SR)
    metrics = measure(path, 69, 440)
    assert abs(metrics["measuredHz"] - 440) < 0.3 and abs(metrics["decay"] - 0.7) < 0.05
    assert abs(metrics["weights"][1] - 0.25) < 0.01
    z = o.tone("pulse", 69, 0.4, 1, 440, 0, {"pulse": [metrics]})
    assert np.max(abs(z)) > 0.01 and np.isfinite(z).all()
    print(
        "Calibration using a synthetic test signal",
        metrics["measuredHz"],
        "Hz, H2/H1 ratio",
        round(metrics["weights"][1], 4),
    )
for style in o.BEATS:
    for variant in ("manual", "auto", "keyboard"):
        bar = {"chord": "Gm7", "rhythm": style, "mode": variant, "fill": True}
        e, _ = o.arrange({"bars": [bar], "meter": 3 if style == "waltz" else 4})
        assert any(evt[0] == "drums" for evt in e)
        assert any(evt[0] == "bass" for evt in e) == (variant == "auto")
        assert any(evt[0] == "chord" for evt in e) == (variant != "keyboard")
print(
    "Passed checks for 28 drum sounds, modes, profiles, 4 MIDI presets, CC, clock and synthetic calibration."
)


# The shipped button bank is verified offline, independently of the source slicer.
def verify_hybrid():
    import pyloudnorm as pyln
    from calibrate import interpolate, scan
    from omni import analog as a

    assert set(a.BUTTONS) == {f"{n}:{q}" for n in range(12) for q in list(o.SHAPES)[:7]}
    for key in a.BUTTONS:
        root, kind = key.split(":")
        clip = a.button(key)
        assert len(clip) == 96000 and 0.118 < np.std(clip) < 0.122
        spectrum = abs(np.fft.rfft(clip * np.hanning(len(clip))))
        for note in o.plate(o.NAMES[int(root)] + kind)[:3]:
            k = round(4 * o.freq(note))
            assert spectrum[k - 9 : k + 10].max() > spectrum.max() * 0.025, (key, note)
        k = round(4 * o.freq(42 + (int(root) - 6) % 12))
        assert abs(np.argmax(spectrum[k - 5 : k + 6]) - 5) <= 1
    for note in a.KIT:
        assert np.isfinite(a.percussion(note)).all() and np.std(a.percussion(note)) > 0.001
    assert np.std(a.recorded("0:", 8, 434)[o.SR * 7 : o.SR * 8]) > 0.1
    for name in a.VOICES:
        y = a.oscillator(name, 440, 0.55, 1, 0, 3, 1, 0)
        assert np.isfinite(y).all() and 0.05 < np.std(y) < 1.5
    assert a.zone({("pulse", 69): None}, "pulse", 72, 3) == 69
    assert a.zone({("pulse", 69): None}, "pulse", 73, 3) is None
    assert a.zone({("pulse", 69): None}, "trem", 69, 3) is None
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        for n in (57, 69):
            t = np.arange(o.SR) / o.SR
            z = 0.5 * np.cos(2 * np.pi * o.freq(n) * t) + 0.1 * np.cos(
                4 * np.pi * o.freq(n) * t + 0.5
            )
            sf.write(folder / f"pulse_{n}.wav", z, o.SR)
        row = interpolate(scan(folder, 440)["pulse"], 63)
        assert abs(row["weights"][1] - 0.2) < 0.01 and abs(row["phases"][1] - 0.5) < 0.01
        assert abs(row["attackWeights"][1] - 0.2) < 0.01
        shifted = a.sampled(z, 3, 440, 0.6, 1, 0, 0)
        assert abs(np.argmax(abs(np.fft.rfft(shifted[:24000], o.SR))) - o.freq(72)) < 1
        sf.write(folder / "ir.wav", [0.7, 0.0, 0.15], o.SR)
        ir = a.read_ir(folder / "ir.wav")
        assert np.isclose(np.linalg.norm(ir), 1)
        score = {
            "bpm": 180,
            "tail": 0.3,
            "lufs": -24,
            "transpose": 2,
            "bars": [
                {"chord": "Bbmaj7", "rhythm": "swing", "model": "om84"},
                {"chord": "Csus4"},
            ],
        }
        events, _ = o.arrange(score)
        assert events.buttons[0] == "0:maj7"
        audio = []
        midi = []
        for j, extra in enumerate(
            (
                {},
                {"output": "line"},
                {"output": "speaker"},
                {"output": "speaker", "ir": ir},
                {"engine": "v2", "output": "line"},
            )
        ):
            target = folder / f"render-{j}"
            o.render({**score, **extra}, target)
            x, sr = sf.read(target.with_suffix(".wav"))
            assert sr == o.SR and x.ndim == (2 if j == 0 else 1)
            assert abs(x).max() <= 0.801 and abs(x[-1]).max() < 1e-5
            if j != 4:
                assert abs(pyln.Meter(sr).integrated_loudness(x) + 24) < 0.05
            audio.append(x)
            midi.append(target.with_suffix(".mid").read_bytes())
        assert all(np.std(a - b) > 0.002 for a, b in itertools.pairwise(audio[1:]))
        assert len(set(midi)) == 1
    print(
        "Verified 84 recorded buttons, fallback synthesis, sample zones, profiles, mono levels, cabinet IR and MIDI parity."
    )


verify_hybrid()


def verify_exchange():
    from calibrate import scan_omni84
    from duet import expand, locate, render_duet

    test = {
        "bpm": 108,
        "meter": 3,
        "model": "om84",
        "mode": "manual",
        "sync": True,
        "a4": 442,
        "transpose": 2,
        "pad": 0,
        "tail": 0.7,
        "bars": [
            {
                "chord": "Bbmaj7",
                "press": 0.5,
                "instantOff": 2,
                "sweeps": [[0.5, 0, 0, 0, 0.8], [0.75, 0, 0, 0, 0.6]],
                "bass": [[0.5, 0, 1.4, 0.7]],
            },
            {"chord": "-", "sweeps": []},
            {"chord": "Cm", "sweeps": [[0, 0, 2, 0.22, 0.6]]},
        ],
        "stylophone": {
            "tracks": [
                {"voice": "classic", "bars": [[[1, "C4", 0.4]], [], [[0.5, "G4", 0.8]]]},
                {"voice": "pad", "follow": "chords"},
                {"voice": "arp", "follow": "root", "shift": 12},
                {"voice": "pluck", "follow": "plate"},
                {"voice": "sub", "follow": "bass"},
            ]
        },
    }
    events, dur = o.arrange(test)
    output = expand(test, events, dur)
    assert output["a4"] == 442 and output["meter"] == 3 and output["seconds"] == dur
    _, pad, arp, pluck, sub = output["tracks"]
    assert pad["bars"][0][0][:3] == [0.5, ["C4", "E4", "B3"], 1.5]
    assert arp["bars"][0][0][1] == "C3" and sub["bars"][0][0][1] == "C2"
    assert all(not track["bars"][1] for track in output["tracks"])
    assert pluck["bars"][0][0][2] == 0.25 and len(pluck["bars"][0]) == 2
    assert "follow" in test["stylophone"]["tracks"][1]
    for invalid in [
        {"meter": 4},
        {"tracks": [{"voice": "pad", "follow": "unknown"}]},
        {"tracks": [{"voice": "pad", "follow": "plate", "bars": [[]]}]},
    ]:
        try:
            expand({**test, "stylophone": invalid}, events, dur)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid score accepted")
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        samples = dest / "Samples" / "SonicStrings"
        samples.mkdir(parents=True)
        t = np.arange(48000) / 48000
        for stem, n in [
            ("SonicStrings1_3A", 69),
            ("SonicStrings2_3A", 69),
            ("Keyboard_3C", 60),
            ("Bass_1C", 36),
        ]:
            y = 0.55 * np.sin(2 * np.pi * o.freq(n) * t) * np.exp(-t / 0.65)
            if stem.startswith("Bass_"):
                y = y[: round(48000 * 0.559)]
            sf.write(samples / (stem + ".wav"), y, 48000)
        profile = scan_omni84(dest)
        assert {k: v[0]["note"] for k, v in profile.items()} == {
            "pulse": 69,
            "trem": 69,
            "steady": 60,
            "bass": 36,
        }
        assert abs(profile["pulse"][0]["measuredHz"] - 440) < 0.3
        render_duet(test, dest / "exchange", False, None, o.arrange, o.render, dest / "score.json")
        assert json.loads((dest / "score.json").read_text()) == output
        print("Verified synth routing and Omni-84 filename mapping with synthetic test tones.")
        try:
            partner = locate(None)
        except FileNotFoundError:
            print("Stylophone Composer optional. Skipped joint audio test.")
            return
        render_duet(test, dest / "joint", True, partner.parents[1], o.arrange, o.render)

        def read(name):
            return sf.read(dest / f"joint{name}.wav")[0]

        x = read("")
        assert x.shape == (round(o.SR * dur), 2) and abs(x).max() <= 0.801
        assert abs(x - read(".omnichord") - read(".stylophone")).max() < 3e-7
        mid = mido.MidiFile(dest / "joint.mid")
        channels = [{m.channel for m in track if m.type == "note_on"} for track in mid.tracks[1:]]
        assert sum(map(len, channels)) == len(set.union(*channels))
        assert len([m for m in mid if m.type == "set_tempo"]) == 1
        assert (dest / "joint.stylophone.tabs.txt").stat().st_size > 0
        print("Verified joint MIDI channels, numbered tabs, stem sum and sample alignment.")


verify_exchange()


def verify_local_defaults():
    """Exercise the private cache without depending on any downloaded library."""
    import zipfile
    from unittest.mock import patch

    import local_profile as lp

    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        data = {
            name: [
                {
                    "note": n,
                    "triggerNote": n - 12,
                    "measuredHz": o.freq(n),
                    "attack": 0.005,
                    "decay": 0.8,
                    "weights": [1, 0.25],
                    "attackWeights": [1, 0.35],
                    "phases": [0, 0],
                }
                for n in range(lo, hi + 1)
            ]
            for name, (lo, hi) in lp.RANGES.items()
        }
        assert sum(map(len, data.values())) == 171
        with (
            patch.object(lp, "home", return_value=root),
            patch.object(Path, "home", return_value=root),
        ):
            assert not lp.default_profile()
            path = root / "Downloads" / "Omni-84-DecentSampler-test.zip"
            path.parent.mkdir()
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("Samples/README.txt", "No audio")
            assert lp.discover() == path
            with patch.object(lp, "from_zip", return_value=data) as importer:
                assert lp.default_profile() == data
                assert lp.default_profile() == data
                importer.assert_called_once_with(path)
            try:
                lp.install(path)
            except ValueError:
                pass
            else:
                raise AssertionError("Incomplete ZIP accepted")
            assert lp.default_profile() == data
            score = {
                "model": "om84",
                "output": "line",
                "seconds": 1.7,
                "pad": 0,
                "bars": [{"chord": "Am7", "bass": [], "sweeps": [[0, 0, 5, 0.29, 0.9]]}],
            }
            for label, extra in (
                ("automatic", {}),
                ("manual", {"profile": data}),
                ("previous", {"profileDriveDb": 0}),
                ("stock", {"calibration": "stock"}),
            ):
                o.render({**score, **extra}, root / label)

            def audio(name):
                return (root / f"{name}.wav").read_bytes()

            assert audio("automatic") == audio("manual")
            assert audio("automatic") != audio("stock")
            assert audio("automatic") != audio("previous")
            assert len({p.read_bytes() for p in root.glob("*.mid")}) == 1
    print(
        "Verified profile discovery, failed import recovery, automatic calibration, headroom and stock override."
    )


verify_local_defaults()


def verify_om84():
    import om84
    import pedal
    from duet import expand
    from tempo import TempoMap

    totals = {
        "rock1": (28, 6, 8),
        "rock2": (26, 4, 8),
        "disco": (45, 10, 11),
        "latin": (35, 8, 7),
        "country": (29, 4, 4),
        "march": (20, 5, 4),
        "tango": (28, 10, 10),
        "blues": (17, 12, 5),
        "swing": (22, 6, 4),
        "waltz": (14, 4, 3),
    }
    assert om84.PATTERNS.keys() == totals.keys()
    for style, expected in totals.items():
        meter = 3 if style == "waltz" else 4
        bars = 1 if style == "blues" else 2
        score = {
            "mode": "auto",
            "model": "om84",
            "rhythmTiming": "grid",
            "rhythm": style,
            "meter": meter,
            "bars": [{"chord": "C", "bpm": 80 + i * 20} for i in range(bars)],
        }
        ev, _ = o.arrange(score)
        drums = [e for e in ev if e[0] == "drums"]
        bass = [e for e in ev if e[0] == "bass"]
        assert (len(drums), len(ev.buttons), len(bass)) == expected
        assert all(e[2] in {36, 37, 38, 42, 49} for e in drums)
        assert all(e[2] in {36, 40, 43} for e in bass)
        if style == "rock1":
            assert np.allclose([ev.tempo.beats(e[1]) for e in bass], [0, 1.5, 2, 4, 5.5, 6, 7, 7.5])
            assert [e[2] for e in bass] == [36, 36, 43, 36, 36, 43, 40, 43]
    for root in roots:
        for buttons, quality in om84.BUTTONS.items():
            assert om84.chord_symbol([root, buttons]) == root + quality

    score = {
        "bpm": 60,
        "mode": "manual",
        "model": "om84",
        "memory": ["C", "-", "G7", "Am"],
        "skipTo": 3,
        "bars": [
            {"pedal": [0, 1, 2, [3, "skip"]], "melody": [[1, "key:0", 0.5, 0.7]]},
            {"pedal": [[0, "repeat"], 0.5], "instantOff": 2},
        ],
    }
    ev, _ = o.arrange(score)
    assert ev.buttons == {0: "0:", 2: "7:7", 3: "9:m", 4: "9:m", 4.5: "0:"}
    assert ev.stops == [6] and any(e[0] == "key" for e in ev)

    for button in range(20):
        keys, _ = o.arrange(
            {
                "model": "om84",
                "mode": "keyboard",
                "transpose": 3,
                "bars": [{"octave": -1, "melody": [[0, f"key:{button}", 0.5, 0.7]]}],
            }
        )
        assert keys.raw[0][2] == 48 + button

    def cc(value):
        return mido.Message("control_change", control=64, value=value)

    capture = pedal.capture(
        dict(score, tempoMap=[[0, 2, 120]]),
        [(7, cc(127)), (7.1, cc(127)), (7.2, cc(0)), (10.5, cc(127))],
    )
    assert [b["pedal"] for b in capture["bars"]] == [[0], [1]]
    bad = [
        {"memory": ["C"] * 52},
        {"tempoMap": [[0, 1, 180], [0, 0.5, 80]]},
        {"tempoMap": [[0, 4, 70]]},
        {"tempoMap": [[0, 0, 320]]},
        {"bars": [{"endBpm": 0}]},
        {"bars": [{"endBpm": 120}], "tempoMap": [[0, 1, 90]]},
    ]
    for change in bad:
        try:
            o.arrange({**score, **change})
        except ValueError:
            pass
        else:
            raise AssertionError(change)
    test = {
        "bpm": 60,
        "tail": 0,
        "tempoMap": [[0, 2, 120]],
        "mode": "studio",
        "bars": [
            {"chord": "C", "sweeps": [[1, 1, 1, 0, 0.8, 4]]},
            {"endBpm": 60, "sweeps": []},
            {"bpm": 100},
        ],
    }
    clock = TempoMap(test)
    assert clock.at(4) == 3 and abs(clock.at(8) - (3 + 4 * math.log(2))) < 1e-9
    assert np.allclose([clock.beats(clock.at(i / 7)) for i in range(105)], np.arange(105) / 7)
    ev, dur = o.arrange(test)
    main = next(e for e in ev if e[0] == "main")
    assert abs(main[3] - (clock.at(5) - 1)) < 1e-9
    partner = expand(dict(test, stylophone={"voice": "pluck", "follow": "plate"}), ev, dur)
    assert partner["bars"][0][0][2] == 4
    ticks = [t for t, m in o.live_messages(ev, test, dur) if m.type == "clock"]
    assert len(ticks) == 12 * 24 and np.allclose(ticks, [clock.at(i / 24) for i in range(288)])
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "ramp.mid"
        o.save_midi(f, ev, test, dur)
        mid = mido.MidiFile(f)
        assert abs(mid.length - dur) < 0.0001
        assert sum(1 for m in mid if m.type == "set_tempo") == 99
    print(
        "Verified ten OM-84 cycles, button combinations, playback cues, pedal edges, tempo ramps, synth follow and MIDI clock."
    )


verify_om84()


def verify_drum_comparison():
    import io
    import zipfile

    import compare_rhythms as cr
    import local_bank
    import om84

    assert cr.identify("Rock 1 (127bpm).wav") == ("rock1", 127)
    assert cr.identify("98 BPM/Country.wav") == ("country", 98)
    assert cr.identify("country.wav") is None
    assert "2A" not in local_bank.HITS[37][1].split()
    sr = 48000
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "Samples" / "Drums"
        source.mkdir(parents=True)
        for stem, hz in [("2G", 1900), ("2G#", 2100), ("2A", 87)]:
            t = np.arange(2000) / sr
            y = np.r_[np.zeros(96), np.cos(2 * np.pi * hz * t) * np.exp(-t * 120)]
            sf.write(source / f"Clave_{stem}.wav", y, sr)
        bundle = root / "bank.zip"
        with zipfile.ZipFile(bundle, "w") as z:
            for stem in ("2A", "2G#", "2G"):
                f = source / f"Clave_{stem}.wav"
                z.write(f, f.relative_to(root))
        folder = local_bank.load(root, set(), {37})[37]
        archive = local_bank.load(bundle, set(), {37})[37]
        assert len(folder) == len(archive) == 2
        for a, b in zip(folder, archive):
            assert np.array_equal(a, b)
            assert np.argmax(abs(a) > 0.05 * abs(a).max()) <= 16

        # A simultaneous hat and kick should register one attack but differ in bass content.
        a = np.zeros(sr * 4)
        b = np.zeros_like(a)
        cell = sr // 8
        t = np.arange(1800) / sr
        hat = np.sin(2 * np.pi * 6000 * t) * np.exp(-t * 150)
        kick = np.sin(2 * np.pi * 87 * t) * np.exp(-t * 50)
        for data, positions in [(a, [0, 4, 8, 12]), (b, [0, 4, 8, 14])]:
            for k in positions:
                j = k * cell
                data[j : j + len(t)] += hat
            data[: len(t)] += kick
        a[4 * cell : 4 * cell + len(t)] += kick
        result = cr.compare(a, sr, b, sr, "rock1", 1)
        assert result["referenceOnly"] == [12] and result["renderOnly"] == [14]
        assert result["referenceOnlyLow"] == [4]
        buf = io.BytesIO()
        sf.write(buf, a, sr, format="WAV")
        with zipfile.ZipFile(root / "loops.zip", "w") as archive:
            archive.writestr("Rock 1 (120bpm).wav", buf.getvalue())
        cr.audit(root / "loops.zip", root / "check.json", stock=True)
        report = json.loads((root / "check.json").read_text(encoding="utf8"))
        assert len(report["missingStyles"]) == 9 and report["loops"][0]["style"] == "rock1"
    for style in om84.PATTERNS:
        ev, _ = o.arrange(cr.drum_score(style, 120, 1, True))
        assert all(e[0] == "drums" for e in ev)
    print(
        "Verified archive order, sample lead-in, isolated drum cycles, extra hits and low-band detection."
    )


verify_drum_comparison()


def verify_native_rhythms():
    import io
    import zipfile
    from unittest.mock import patch

    import compare_rhythms as cr
    import local_bank
    import om84
    from tempo import TempoMap

    def cells(style, lane):
        return [k for k, x in enumerate(om84.PATTERNS[style][lane]) if x == "x"]

    assert cells("disco", "kick")[-1] == 31
    assert cells("latin", "snare") == [0, 6, 12, 20, 26]
    assert cells("tango", "snare") == [0, 4, 8, 12, 14, 16, 20, 24, 28, 30]
    assert cells("march", "snare") == [0, 4, 12, 20, 22, 24, 28, 29, 30, 31]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for style in ("blues", "swing"):
            score = cr.drum_score(style, 120, 1, False)
            ev, dur = o.arrange(score)
            assert dur == 3 and score["meter"] == "6/8"
            assert len(om84.PATTERNS[style]["kick"]) == 24
            for lane, (note, _) in om84.DRUM_ROWS.items():
                steps = [round(t * 8) for part, t, n, *_ in ev if part == "drums" and n == note]
                assert steps == cells(style, lane)
            path = root / f"{style}.mid"
            o.save_midi(path, ev, score, dur)
            mid = mido.MidiFile(path)
            sig = next(m for m in mid if m.type == "time_signature")
            assert (sig.numerator, sig.denominator, sig.clocks_per_click) == (6, 8, 36)
            assert abs(mid.length - 3) < 0.0001
            assert len([m for _, m in o.live_messages(ev, score, dur) if m.type == "clock"]) == 144
        score = cr.drum_score("rock1", 120, 1, False)
        t = np.arange(1200) / 48000
        ref = np.zeros(48000 * 4)
        for cell in cells("rock1", "hat"):
            start = cell * 6000 + 480
            ref[start : start + len(t)] = np.cos(2 * np.pi * 2000 * t) * np.exp(-t * 150)
        buf = io.BytesIO()
        sf.write(buf, ref, 48000, format="WAV")
        archive = root / "Omnidrums.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("Omnidrums/Loops/120bpm/Rock 1 (120bpm).wav", buf.getvalue())
        with patch.object(local_bank, "drum_archive", return_value=archive):
            tape, dur = o.arrange(dict(score, rhythmTiming="tape"))
            automatic, _ = o.arrange(score)
            assert automatic.tape_used and automatic == tape
            for options in (
                {"rhythmTiming": "grid"},
                {"calibration": "stock"},
                {"omnidrums": False},
                {"localBank": False},
            ):
                dry, _ = o.arrange({**score, **options})
                assert not dry.tape_used and dry[0][1] == 0
            assert 0.007 < tape[0][1] < 0.014
            assert dur == 4 and tape.tempo.at(4) == 2
            assert tape[0][1] == tape[1][1]
        tempo = TempoMap({"meter": "6/8", "bpm": 120, "bars": [{}, {"bpm": 60}]})
        assert tempo.at(6) == 4.5
    print("Verified corrected lanes, 6/8 clock, private timing and native MIDI signatures.")


verify_native_rhythms()


def verify_original_samples():
    from unittest.mock import patch

    import local_bank
    import percussion
    import sample_bank

    # Never call discovery or use recorded oscillators for a self-contained export.
    with (
        tempfile.TemporaryDirectory() as folder,
        patch.object(o, "default_profile", side_effect=AssertionError("private profile read")),
        patch.object(local_bank, "drum_archive", side_effect=AssertionError("private drum read")),
        patch.object(o.analog, "recorded", side_effect=AssertionError("recorded chord read")),
        patch.object(o.analog, "oscillator", side_effect=AssertionError("wavetable read")),
        patch.object(o.analog, "percussion", side_effect=AssertionError("recorded kit read")),
    ):
        root = Path(folder)
        bank = sample_bank.Bank(o)
        for name in bank.voices:
            y = bank.note(name, 63, 0.18)
            assert np.isfinite(y).all() and np.max(abs(y)) > 0.05
        for layer in ("pulse", "steady", "bass", "trem"):
            y = bank.note(layer, 69, 0.6)
            assert abs(np.argmax(abs(np.fft.rfft(y[:24000], 48000))) - 440) <= 1
        for name in ("button:Dbmaj7", "pulse:A4", "om84:42", "om108:36"):
            _, y = next(bank.entries(name))
            assert len(y) > 256 and np.isfinite(y).all()
        hats = bank.hit("om84", 49)
        slow = percussion.articulate(hats, 49, "waltz", 100, {36, 49})
        fast = percussion.articulate(hats, 49, "country", 100, {36, 49})
        assert np.std(slow[:400]) < 0.05 * np.std(fast[:400])
        assert np.std(slow[1600:2500]) > 0.001
        a = bank.hit("om84", 42)
        assert np.array_equal(a, bank.hit("om84", 42, 3))
        assert not np.array_equal(a, bank.hit("om84", 42, 1))
        exported = root / "export"
        sample_bank.export(o, "pulse:A4", exported)
        saved = sample_bank.Bank(o, exported)
        np.testing.assert_allclose(
            saved.note("pulse", 69, 0.5)[:12000], bank.note("pulse", 69, 0.5)[:12000], atol=1e-6
        )
        score = {
            "model": "om84",
            "calibration": "stock",
            "bpm": 136,
            "mode": "auto",
            "rhythm": "latin",
            "bars": [{"chord": "Am", "sweeps": [[0, 0, 4, 0.23, 0.6]]}],
            "output": "line",
            "tail": 0.3,
        }
        for label, options in [("synth", {"sampleBank": "builtin"}), ("disk", {"_bank": saved})]:
            o.render({**score, **options}, root / label)
            data, sr = sf.read(root / (label + ".wav"))
            assert sr == 48000 and 0.01 < max(abs(data)) < 0.801 and abs(data[-1]) < 1e-4
        assert (root / "synth.mid").read_bytes() == (root / "disk.mid").read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        bad = Path(tmp) / "broken.zip"
        bad.write_bytes(b"invalid")
        with patch.object(local_bank, "drum_archive", return_value=bad):
            clean = {k: v for k, v in score.items() if k != "calibration"}
            assert not o.arrange(clean)[0].tape_used
    print(
        "Verified original voices, on-disk playback, articulation, stock isolation and automatic fallback."
    )


verify_original_samples()
