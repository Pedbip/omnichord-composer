"""Audit the Night Crossing render and play every guest through a Stylophone synth."""

import argparse
import json
import tempfile
from pathlib import Path

import duet
import mido
import numpy as np
import omni
import orchestra
import soundfile as sf


def check(folder, stylophone):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    parts = manifest["parts"]
    score = json.loads((folder / "session.json").read_text(encoding="utf8"))
    assert set(parts) == {"omnichord", *orchestra.ENGINES}
    melody, duration = omni.arrange(score)
    clock = melody.tempo
    mix, sr = sf.read(folder / "mix.wav")
    assert sr == 48000 and mix.shape == (round(sr * duration), 2)
    assert np.isfinite(mix).all() and 0 < abs(mix).max() < 0.801 and abs(mix[-960:]).max() < 0.002
    midi = mido.MidiFile(folder / "mix.mid")
    assert abs(midi.length - duration) < 0.002
    ports = [m.port for track in midi.tracks for m in track if m.type == "midi_port"]
    assert len(set(ports)) == len(ports) >= 9
    total = np.zeros_like(mix)
    tracks = []
    patches = iter(["pluck", "pad", "cross", "saw", "blip", "sub", "arp"])
    for name, part in parts.items():
        x, r = sf.read(folder / (name + ".wav"))
        start = part["startSeconds"]
        assert r == sr and x.shape == mix.shape and abs(x).max() > 0.0001
        assert not np.any(x[: round(start * r)])
        total += x
        local = list(orchestra.stream(folder / (name + ".mid"), clock, start))
        notes = [(t, m.note) for t, _, m in local if m.type == "note_on" and m.velocity]
        assert notes
        merged = []
        for tr in midi.tracks[1:]:
            port = None
            tick = 0
            for msg in tr:
                tick += msg.time
                if msg.type == "midi_port":
                    port = msg.port
                if port in part["ports"] and msg.type == "note_on" and msg.velocity:
                    merged.append((tick, msg.note))
        assert sorted(merged) == sorted(notes), name
        if name in score["ensemble"]:
            track = {"voice": next(patches), "name": name, "followPart": name, "gain": 0.15}
            if name == "handmusic":
                track["triggerNote"] = 50
            orchestra.follow_part(track, {name: local}, len(score["bars"]), score.get("meter", 4))
            tracks.append(track)
    error = np.max(abs(total - mix))
    assert error < 1.5e-6
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "render" / "synth"
        dest.parent.mkdir()
        data = duet.expand(dict(score, stylophone={"tracks": tracks}), melody, duration)
        orchestra.native(duet.locate(stylophone), data, dest)
        synth = mido.MidiFile(dest.with_suffix(".mid"))
        assert len(synth.tracks) == 8 and all(
            any(m.type == "note_on" and m.velocity for m in row) for row in synth.tracks[1:]
        )
    print(
        f"Verified nine stems, MIDI timing and ports, seven guest-to-synth routes. Maximum stem error {error:.2g}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--stylophone-dir", type=Path)
    args = parser.parse_args()
    check(args.folder, args.stylophone_dir)
