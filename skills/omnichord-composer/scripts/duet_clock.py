"""Apply an Omnichord timeline to an installed Stylophone Composer in a separate process."""

import json
import sys
from dataclasses import replace
from pathlib import Path

import mido
import soundfile as sf
from tempo import TempoMap


def retime(song, clock, seconds):
    def convert(beat):
        return clock.at(beat) / song.beat

    parts = []
    for part in song.parts:
        strokes = []
        for stroke in part.strokes:
            if clock.at(stroke.end) > seconds + 0.5 / 48000:
                raise ValueError("seconds cuts a Stylophone stroke")
            strokes.append(
                replace(
                    stroke,
                    start=convert(stroke.start),
                    end=convert(stroke.end),
                    points=tuple((convert(t), n) for t, n in stroke.points),
                )
            )
        parts.append(replace(part, strokes=strokes))
    return replace(song, parts=parts, seconds=seconds)


def main(cli, prefix, conductor, timing):
    sys.path.insert(0, str(cli.parent))
    import stylo

    data = json.loads(prefix.with_suffix(".json").read_text(encoding="utf8"))
    score = json.loads(timing.read_text(encoding="utf8"))
    clock = TempoMap(score)
    song = stylo.compile_score(data)
    mid = stylo.midi_file(song)
    mid.tracks[0] = mido.MidiFile(conductor).tracks[0]
    mid.save(prefix.with_suffix(".mid"))
    timed = retime(song, clock, score["seconds"])
    audio, _ = stylo.mix(timed, False)
    sf.write(prefix.with_suffix(".wav"), audio, stylo.SR, subtype="PCM_24")
    if any(p.voice in stylo.LOW for p in song.parts):
        lines = stylo.tabs(song).splitlines()
        if len(clock.rates) > 1:
            lines[0] = "Variable BPM |" + lines[0].split("|", 1)[1]
        if score.get("meter") == "6/8":
            lines[0] = lines[0].replace("3/4", "6/8")
        starts = iter(s.start for p in timed.parts if p.voice in stylo.LOW for s in p.strokes)
        for i, line in enumerate(lines):
            fields = line.split()
            if (
                fields
                and fields[0].replace(".", "", 1).isdigit()
                and len(fields) > 1
                and "/" in fields[1]
            ):
                lines[i] = f"{next(starts) * song.beat:8.3f}" + line[8:]
        prefix.with_suffix(".tabs.txt").write_text("\n".join(lines) + "\n", encoding="utf8")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
