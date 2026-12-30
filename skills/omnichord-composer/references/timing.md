# Tempo, meter and synchronization

Use the same clock for the arrangement, audio, MIDI and partner parts. Decide where the first sound, important changes, last attack and final silence should land. Count release time separately.

## Translate a brief to a score

| Request | Score choice |
|---|---|
| Four bars in 12 seconds with two seconds for decay | In 4/4 use `"bpm":96,"tail":2`. The performance lasts ten seconds. |
| Start the fourth bar at 110 BPM | Set `"bpm":110` inside `bars[3]`. The new rate carries forward. |
| Rise from 80 to 120 over two equal bars | Start at 80. Set `"endBpm":100` in the first bar and `"endBpm":120` in the next. For slowing down, choose decreasing targets. |
| Drop to 72 halfway through the third 4/4 bar | Put `"tempoMap":[[2,2,72]]` at the score root. Each entry is `[bar,beat,bpm]`. |
| Change the harmony twice per bar | Put symbols in `memory` and trigger them with `"pedal":[0,2]` in 4/4 or `"pedal":[0,1.5]` in 6/8. This changes harmony independently of tempo. |
| Change from Rock 1 to Disco | Set `rhythm` on the first bar of each section. Bar overrides apply to that bar only, so repeat the new style in subsequent bars or use it as the global default. A tempo change alone keeps the pattern moving. |
| Align a hit exactly with a cut | Choose `"rhythmTiming":"grid"`, calculate the local beat below and write `hits` or a single-contact sweep. Inspect the exported attack. A sample's peak can arrive after its trigger. |
| Add space without changing speed | Use explicit rests. In manual mode clear the held chord with `"chord":"-"` and turn the rhythm `"off"`. For studio silence clear automatic `sweeps` and `bass` as well. Allow for ringing tails. |
| Switch from 4/4 to 3/4 or 6/8 | Render separate sections with the appropriate meter and align the boundary in the edit. A bar-level `meter` is ignored. |

Use one score-wide `meter`. Beat positions, sweep spread, gates, held hits, chord lengths and pedal offsets are in **quarter notes**. An eighth note is 0.5, a sixteenth is 0.25 and an eighth-note triplet is 1/3. `tail`, `seconds` and `fade` use seconds. `sustain` is a multiplier. Tremolo and vibrato have their own modulation rates.

| Meter | Quarters per bar | Native OM-84 patterns |
|---|---:|---|
| `4` | 4 | `rock1 rock2 disco latin country march tango` |
| `3` | 3 | `waltz` |
| `"6/8"` | 3 | `blues swing`, two dotted-quarter pulses per bar |

The engine uses 20–300 quarter notes per minute. If the player specifies a dotted-quarter pulse of 60 in 6/8, enter 90. A bar then lasts two seconds. Keep a BPM given in quarter notes unchanged. Clarify the beat unit if it would materially affect synchronization.

## Check the clock

At a constant rate, `bpm = 60 × bars × quartersPerBar / (targetSeconds − tail)`. For a ramp, the rate changes linearly in beats. The engine integrates the rate over 24 slices per quarter. A simple arithmetic average of the two BPM values will give the wrong duration. Use the clock below for a mixed timeline.

- Sort `tempoMap` by bar and beat. Events need distinct positions after rounding to 960 ticks per quarter. A beat equal to the bar length belongs at beat zero of the next bar.
- A bar can set both its starting `bpm` and its target `endBpm`. Keep `tempoMap` out of ramp bars. In a bar with a starting `bpm`, the first map point must follow beat zero.
- The final `seconds` includes the release and overrides `tail`. It can leave extra silence or truncate a release. The fade sits inside the duration. Allow at least one second total and keep the last attack before the end.
- For a fixed duration with a variable tempo and no fixed BPM anchors, calculate the playing time with `clock.at(len(bars) * quarters)`. Multiply **all** rates, including the initial BPM, ramp endpoints and map values, by `playingTime / (targetSeconds - tail)`. Check 20–300 BPM and measure again. When a BPM must stay fixed, adjust the arrangement or an unconstrained section instead.

Run this from the skill folder with the score's Python environment. The example reads [Tide Clock](../assets/tide-clock.json). Substitute the working score and the desired edit time.

```python
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("scripts").resolve()))
import omni
from tempo import meter_beats

score = json.loads(Path("assets/tide-clock.json").read_text(encoding="utf-8-sig"))
events, duration = omni.arrange(score)
clock = events.tempo
quarters = meter_beats(score)
end = len(score["bars"]) * quarters
print("Bar starts and end", [round(clock.at(i), 4) for i in range(0, end + 1, quarters)])
print("Playing time", clock.at(end), "file duration", duration)
cut = 6.0
if 0 <= cut < min(duration, clock.at(end)):
    tick = round(clock.beats(cut) * 960)
    bar, offset = divmod(tick, 960 * quarters)
    if bar < len(score["bars"]):
        print("Zero-based bar and local beat", bar, offset / 960)
```

`clock.at` takes an absolute beat. `clock.beats` takes seconds from the start. `clock.gate(start, length)` gives the elapsed seconds of a held note, even across tempo changes. In Tide Clock, the first ramp starts at 6.000 s in bar index 2. Disco enters at about 10.866 s in bar index 4.

## Worked 6/8 example

The first two bars play a full Swing cycle. The second bar accelerates, the third changes tempo on its second pulse, and the fourth begins slower. The first four bar starts are about 0, 2, 3.823 and 5.657 seconds. The performance ends at 8.157 seconds and the 1.6-second release brings the file to 9.757 seconds.

```json
{
  "model":"om84", "mode":"auto", "meter":"6/8", "rhythm":"swing",
  "bpm":90, "tempoMap":[[2,1.5,90]], "tail":1.6, "rhythmTiming":"grid",
  "memory":["Dm7","Fmaj7","Bb","A7","Dm7","Gm7","A7","Dm"],
  "bars":[
    {"pedal":[0,1.5], "sweeps":[[0,0,4,0.45,0.7]]},
    {"pedal":[0,1.5], "endBpm":108, "melody":[[1.5,"key:9",1,0.45]]},
    {"pedal":[0,1.5], "sweeps":[[1.5,5,2,0.55,0.65]]},
    {"pedal":[0,1.5], "bpm":72, "sweeps":[[1.5,0,5,0.7,0.7]]}
  ]
}
```

For audio and MIDI checks, compare `soundfile.info(wav_path).duration` with `mido.MidiFile(midi_path).length` and the planned duration. Allow for sample, tick and MIDI tempo rounding. Inspect the time signature as well as the tempo events. The MIDI file stores the tempo map at 960 ticks per quarter. Real-time MIDI clock uses 24 pulses per quarter and belongs to the [transmission preview](panel.md#midi). [Native timing](om84.md#drum-loop-comparison) adds small offsets to panel drum triggers while the score clock stays fixed. Keep [duet timing](duets.md#variable-tempo) on the Omnichord side.
