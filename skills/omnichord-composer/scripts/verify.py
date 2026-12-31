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
import models
import numpy as np
import omni as o
import soundfile as sf
from sample_bank import Bank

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
    events, _ = o.arrange(
        {"panelOnly": False, "bars": [{"rhythm": style}], "meter": 3 if style == "waltz" else 4}
    )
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
            y = Bank(o).note(layer, n, 0.08, 0.2, 440, 0)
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
for style in o.BEATS:
    for variant in ("manual", "auto", "keyboard"):
        bar = {"chord": "Gm7", "rhythm": style, "mode": variant, "fill": True}
        e, _ = o.arrange({"panelOnly": False, "bars": [bar], "meter": 3 if style == "waltz" else 4})
        assert any(evt[0] == "drums" for evt in e)
        assert any(evt[0] == "bass" for evt in e) == (variant == "auto")
        assert any(evt[0] == "chord" for evt in e) == (variant != "keyboard")
print(
    "Passed checks for 28 drum sounds, modes, profiles, 4 MIDI presets, CC, clock and native voices."
)


def verify_native():
    import pyloudnorm as pyln
    from omni import analog as a

    bank = Bank(o)
    for root in range(12):
        for kind in o.SHAPES:
            clip = bank.button(f"{root}:{kind}", 0.35)
            spec = abs(np.fft.rfft(clip[:14400] * np.hanning(14400), 48000))
            for n in o.plate(o.NAMES[root] + kind)[:3]:
                k = round(o.freq(n))
                assert spec[k - 3 : k + 4].max() > spec.max() * 0.02, (root, kind, n)
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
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
        "Verified 108 native buttons, additive synthesis, impulse response, profiles, mono levels, cabinet IR and MIDI parity."
    )


verify_native()


def verify_exchange():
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
                {
                    "voice": "classic",
                    "bars": [[[1, "C4", 0.4]], [], [[0.5, "G4", 0.8]]],
                },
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
        render_duet(
            test,
            dest / "exchange",
            False,
            None,
            o.arrange,
            o.render,
            dest / "score.json",
        )
        assert json.loads((dest / "score.json").read_text()) == output
        print("Verified synth routing and partner score export.")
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
    import om84

    assert cr.identify("Rock 1 (127bpm).wav") == ("rock1", 127)
    assert cr.identify("98 BPM/Country.wav") == ("country", 98)
    assert cr.identify("country.wav") is None
    sr = 48000
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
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

    import compare_rhythms as cr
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
        native, dur = o.arrange(score)
        grid, _ = o.arrange(dict(score, rhythmTiming="grid"))
        assert native.native_timing and dur == 4 and len(native) == len(grid)
        assert native[0][1] == grid[0][1] == 0
        assert any(a[1] > b[1] for a, b in zip(native, grid))
        assert all(0 <= a[1] - b[1] <= 0.012001 for a, b in zip(native, grid))
        assert o.arrange(dict(score, rhythmTiming="tape"))[0] == native
        tempo = TempoMap({"meter": "6/8", "bpm": 120, "bars": [{}, {"bpm": 60}]})
        assert tempo.at(6) == 4.5
    print("Verified corrected lanes, 6/8 clock, modeled timing and native MIDI signatures.")


verify_native_rhythms()


def verify_original_samples():
    from unittest.mock import patch

    import percussion
    import sample_bank

    with (
        tempfile.TemporaryDirectory() as folder,
        patch.object(sf, "read", side_effect=AssertionError("sample read")),
        patch.object(np, "fromfile", side_effect=AssertionError("wavetable read")),
        patch.object(Path, "home", side_effect=AssertionError("home discovery")),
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
        assert sf.info(exported / "pulse_69.wav").samplerate == 48000
        for model, panel in models.PANELS.items():
            score = {
                "model": model,
                "mode": "auto",
                "bpm": 136,
                "panelOnly": True,
                "rhythm": "rock1",
                "bars": [{"chord": "Am", "sweeps": [[0, 0, 4, 0.23, 0.6]]}],
                "output": "line",
                "tail": 0.3,
            }
            o.render(score, root / model)
            for voice in panel.get("keyboardVoices", []):
                keys, _ = o.arrange(
                    {
                        "model": model,
                        "panelOnly": True,
                        "key": voice,
                        "mode": "keyboard",
                        "bars": [{"melody": [[0, "key:7", 0.5, 0.65]]}],
                    }
                )
                assert keys[0][2] == 67
            for name in panel["voices"]:
                for style in panel["rhythms"]:
                    meter = (
                        3
                        if style == "waltz"
                        else "6/8"
                        if model in ("om36", "om84") and style in ("blues", "swing")
                        else 4
                    )
                    events, _ = o.arrange(dict(score, voice=name, rhythm=style, meter=meter))
                    assert any(e[0] == "main" for e in events)
                    assert any(e[0] == "drums" for e in events)
            for root_name in panel["roots"]:
                for quality in panel["qualities"]:
                    o.arrange(dict(score, bars=[{"chord": root_name + quality}]))
        for model, options in [
            ("om27", {"bars": [{"chord": "F#"}]}),
            ("om36", {"memory": ["D"]}),
            ("om200m", {"memory": ["D"] * 81}),
            ("om300", {"rhythm": "funk"}),
            ("om100", {"voice": "fm"}),
        ]:
            try:
                o.arrange(dict(score, model=model, **options))
            except ValueError:
                pass
            else:
                raise AssertionError((model, options))
    print("Verified all panel choices, native rendering without sample discovery and WAV export.")


verify_original_samples()


def verify_families():
    tour = json.loads(
        (Path(__file__).resolve().parents[1] / "assets" / "nine-panels.json").read_text(
            encoding="utf-8-sig"
        )
    )
    assert set(o.arrange(tour)[0].models) == set(models.PANELS)
    for model, spec in models.PANELS.items():
        symbols = [r + q for r in spec["roots"] for q in spec["qualities"]]
        assert len(set(symbols)) == spec["chords"]
        ev, _ = o.arrange(
            {
                "model": model,
                "panelOnly": True,
                "mode": "manual",
                "bars": [{"chord": symbol} for symbol in symbols],
            }
        )
        assert len(ev.buttons) == spec["chords"]

    combo = {
        "model": "OM-27",
        "panelOnly": True,
        "mode": "auto",
        "rhythm": ["rock", "latin"],
        "bars": [{"chord": "Eb7"}],
    }
    events, _ = o.arrange(combo)
    hits = [(t, n) for part, t, n, *_ in events if part == "drums"]
    assert hits and len(hits) == len(set(hits))
    for model in ("om250m", "om300"):
        events, _ = o.arrange(
            dict(
                combo,
                model=model,
                rhythm="rock3",
                bars=[{"section": "intro", "chord": "C"}, {"section": "ending", "chord": "G"}],
            )
        )
        assert {e[2] for e in events if e[0] == "drums"} >= {36, 38, 45, 49}
    for model in ("om36", "om84", "om108"):
        events, _ = o.arrange({"model": model, "bars": [{"chord": "G"}]})
        assert any(e[0] == "sub" for e in events) == (model != "om36")
    for model in ("om150", "om250m", "om300"):
        normal = dict(combo, model=model, rhythm="rock1")
        plain, _ = o.arrange(normal)
        enhanced, _ = o.arrange(dict(normal, chordPlus=True))
        assert [e for e in plain if e[0] == "drums"] == [e for e in enhanced if e[0] == "drums"]
        assert len(enhanced) > len(plain)
    for model in ("om200m", "om250m", "om300"):
        for key, voice in models.PANELS[model]["pairs"].items():
            seq, _ = o.arrange(dict(combo, model=model, rhythm="off", key=key))
            assert seq.voices == [voice]
    print("Verified paired panels, OM-27 rhythm combinations and later intro and ending controls.")


verify_families()


def verify_default_panel():
    for model in models.PANELS:
        simple = {"model": model, "bars": [{"chord": "G"}]}
        assert o.arrange(simple) == o.arrange(dict(simple, panelOnly=True))
    for cfg in [
        {"model": "om27", "bars": [{"chord": "Cmaj7"}]},
        {"model": "om27", "bars": [{"melody": [[0, "D4", 0.5, 0.7]]}]},
        {"model": "om84", "bars": [{"rhythm": "funk"}]},
        {"model": "om100", "voice": "fm", "bars": [{}]},
        {"model": "om250m", "voice": "harp", "key": "organ", "bars": [{}]},
        {"model": "om36", "memory": ["C"], "bars": [{}]},
        {"model": "om27", "transpose": 1, "bars": [{}]},
        {"model": "om27", "mode": "manual", "bars": [{"panelOnly": False, "chord": "Gmaj7"}, {}]},
    ]:
        for strict in (cfg, dict(cfg, panelOnly=True)):
            try:
                o.arrange(strict)
            except models.PanelError as e:
                assert "--creative" in str(e)
            else:
                raise AssertionError(strict)
        assert o.arrange(dict(cfg, panelOnly=False))[0]
    for invalid in (None, "false", 0, 1):
        try:
            o.arrange({"panelOnly": invalid, "bars": [{}]})
        except TypeError as e:
            assert "boolean" in str(e)
        else:
            raise AssertionError(invalid)
    hybrid = {
        "model": "om27",
        "bars": [{"chord": "G"}, {"chord": "Cmaj7", "panelOnly": False}, {"chord": "D7"}],
    }
    assert o.arrange(hybrid)[0]
    # The exception lasts one bar. The next bar inherits the score default again.
    try:
        o.arrange(dict(hybrid, bars=[*hybrid["bars"], {"chord": "Am7"}]))
    except models.PanelError as exc:
        assert "Bar 3 " in str(exc)
    else:
        raise AssertionError("Creative setting leaked into a subsequent bar")
    assert "panelOnly" not in hybrid and "panelOnly" not in hybrid["bars"][0]
    for path in (sk / "assets").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict) and "bars" in data:
            assert o.arrange(data)[0], path
    print("Verified panel defaults, creative overrides, held chords and bundled scores.")


verify_default_panel()


def verify_ensemble():
    import orchestra
    from tempo import TempoMap

    data = table("chords.csv")
    assert len(data) == 108 and {d["symbol"] for d in data} == set(rows)
    for row in data:
        root, suffix = o.pitch(row["symbol"])
        assert row["OM-108 buttons"] == o.buttons(
            next(r for r in o.PANEL_ROOTS if o.pitch(r)[0] == root), suffix
        )
        assert row["first three contacts"] == " ".join(o.label(n) for n in rows[row["symbol"]][:3])
    assert [sum(m in d["panels"].split() for d in data) for m in models.PANELS] == [
        v["chords"] for v in models.PANELS.values()
    ]
    assert o.buttons("C", "sus4") == "C major + F seventh"
    assert o.buttons("C", "add9") == "C major + F minor"
    clock = TempoMap({"bpm": 120, "bars": [{}, {"bpm": 60}]})
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "ports.mid"
        midi = mido.MidiFile(ticks_per_beat=480)
        for port in [0, 1]:
            tr = midi.add_track()
            tr.append(mido.MetaMessage("midi_port", port=port))
            tr.append(mido.Message("note_on", note=60 + port, time=480))
            tr.append(mido.Message("note_off", note=60 + port, time=480))
        midi.save(path)
        messages = list(orchestra.stream(path, clock, 1.5))
        assert [msg[:2] for msg in messages] == [(3840, 0), (3840, 1), (4320, 0), (4320, 1)]
        for voice in orchestra.duet.SYNTHS:
            track = {"voice": voice, "followPart": "guest", "triggerNote": 48}
            orchestra.follow_part(track, {"guest": messages}, 2, 4)
            assert len(track["bars"][1]) == 1 and track["bars"][1][0][1] == "C3"
        missing = orchestra.locations([f"handpan={tmp}"])
        assert missing["handpan"] is None
        try:
            orchestra.render_group(
                {"ensemble": {"../escape": {"score": {}}}},
                Path(tmp) / "unsafe",
                False,
                [],
                o.arrange,
                o.render,
            )
        except ValueError:
            pass
        else:
            raise AssertionError("Unsafe guest ID accepted")
    print("Verified 108 chord entries, independent MIDI ports and all synth trigger voices.")


verify_ensemble()
