# Writing a score

See [multi-instrument sessions](ensemble.md) for `ensemble`, `includeOmnichord`, `mixLufs` and guest-to-synth routing. List companions with `--companions` and supply trusted locations with `--composer-dir name=path`.

All Omnichord sounds are synthesized locally. `--bank builtin` and `"sampleBank":"builtin"` select the native path. The command line can override `engine` with `--engine v4` and `output` with `--output line`. Use [model selection](models.md) for a hardware-oriented score. Add an optional `recipe` object for [sound design](samples.md).

For music with the Stylophone and synth engine, see the [duet guide](duets.md). This page covers studio mode. See the [panel guide](panel.md) for automatic accompaniment, mono output, sustained contacts, vintage profiles, drums, fills, and MIDI.

Read [timing and scene sync](timing.md) for scene lengths, 6/8, ramps and mid-bar changes. Bar numbers and local beats start at zero. Musical times are in quarter-note beats. Only `seconds`, `tail`, and `fade` use seconds. Tuning is in Hz. This example has six seconds of music and a two-second tail.

```json
{
  "bpm": 80, "meter": 4, "tail": 2, "voice": "omni1", "sub": 0.36,
  "bars": [
    {"chord":"Gm7", "sweeps":[[0,0,5,0.45,0.8],[2,6,3,0.6,0.5]],
     "melody":[[0.75,"D5",1.25,0.65]], "bass":[[0,0,2,0.64]]},
    {"chord":"C", "sweeps":[[0,0,6,1.1,0.68]], "bass":[], "pad":0.12}
  ]
}
```

## Global settings

| Field | Default | Purpose |
|---|---|---|
| `stylophone` | absent | Optional partner score containing written tracks or synth followers |
| `duetMix` | optional | Post-render balance of the Omnichord and partner buses |
| `engine` | `v4` | Native synthesis. `v3` aliases the modern engine. `v2` selects legacy synthesis |
| `model` | `om108` | The [panel and sound family](models.md), also selectable per bar |
| `panelOnly` | true | Check the selected model’s panel. Use `false` to combine features from different models |
| `rhythmTiming` | `native` | Estimated offsets for the OM-84 bank. `grid` keeps strict drum placement |
| `recipe` | optional | Sound parameters from [the export guide](samples.md) |
| `output` | `studio` | Stereo studio, dry mono `line` or mono `speaker`. The CLI can override this |
| `buttonVoicing` | true | Combine the chord with its lower root. False plays component tones separately |
| `imperfection` | 1 | 0–2 for modeled oscillator drift and register tolerances |
| `bars` | required | List of bars |
| `bpm`, `meter` | 90, 4 | 20–300 quarter notes per minute, meter 3, 4 or `"6/8"` for OM-84 Swing and Blues |
| `tail` | 2.4 | Extra time after the score. At constant tempo, length = bars × quarters per bar × 60 / bpm + tail |
| `seconds` | calculated | Total duration including fade. Overrides tail. Avoid cutting off releases. It does not stretch the piece |
| `fade`, `room` | 0.67, 0.22 | Final fade length and stereo room gain. Use room 0 for a dry recording |
| `a4` | 440 | Integer from 434 to 446. Affects the audio only |
| `transpose`, `octave` | 0, 0 | −6 to +6 semitones for the plate, chords, and bass. Keyboard octave is −1, 0, or 1. To shift the entire piece, transpose the written melody as well |
| `lufs`, `seed` | −16, 84 | Target integrated loudness with a sample peak ceiling of 0.80, and seed for timing, dynamics, and noise |

For the source of the panel drum offsets read [the rhythm audit](om84.md#drum-loop-comparison).

See [variable tempo, memory cues and the ten OM-84 rhythms](om84.md). Use `bpm` in a bar for a speed change, `endBpm` for a ramp and `tempoMap` for mid-bar changes.

To fit N bars at constant tempo into S seconds with a T-second tail, use `bpm = 60 × N × quartersPerBar / (S − T)`. Count three quarters in 3/4 and 6/8, four in 4/4. Start with a 1.5–2.5 second tail and adjust by ear. Memory usage scales with duration. For longer cues, render musical sections with tails and join them in the edit.

## Inside each bar

- `chord` accepts C, Db, D, Eb, E, F, F#, G, Ab, A, Bb, B and enharmonic spellings. Use `C Cm C7 Cmaj7 Cm7 Caug Cdim Csus4 Cadd9` as suffix examples. CM7 also works. Defaults to C in studio mode.
- `sweeps` contains gestures of the form `[beat, first contact, last contact, sweep duration, intensity]`. Contact indices are integers from 0 to 12. The final attack lands at the end of the sweep. Reverse the indices to sweep back. Use `[2,4,4,0,0.7]` for a single tap. Add an optional sixth value for the gate of each contact in beats. The default `[[0,0,5,0.48,0.7]]` applies only in studio mode without pedal cues. Octave jumps are part of the plate layout.
- `melody` contains `[beat, note with octave or MIDI number, duration, intensity]`. Defaults to an empty list. The keyboard plays on a separate layer. Omni 1 gives priority to the last key pressed and resumes the earlier key on release.
- `bass` uses the same format. An integer here is a semitone offset from the low root. An explicit note such as "A2" also works. The studio default is `[[0,0,1.7,0.67]]`. Auto mode supplies a pattern when a rhythm is running. An explicit `bass` array replaces it.
- `level` scales the whole bar. Default 1. Normal gains and intensities range from 0 to 1. Use level 0 to mute a bar, or an empty list or zero gain for one part.

## Where controls belong

Set `meter`, `tempoMap`, tuning, `transpose`, `add9`, `memory`, `memoryRepeat`, `skipTo`, `rhythmTiming`, `recipe`, MIDI routing, `output` and mix settings at the score root. Set `bpm` at the root or on a bar. Only tempo changes carry forward as a new tempo. `endBpm` belongs inside a bar.

Write `chord`, `press`, `chordLength`, `pedal`, `instantOff`, `sweeps`, `melody`, `bass`, `hits` and `fill` inside bars. Use `hold` for chord retention between bars. A rhythmic rest, a blank chord and an instant stop have [different effects](panel.md#performance-controls).

`panelOnly` accepts JSON booleans at the score root and per bar. A bar override lasts for that bar alone. Use `--creative` to force `false` or `--panel-only` to force `true` across the entire score for one render. The flags leave the source JSON intact. See [panel details](models.md#reading-the-panel).

The settings below accept both global values and per-bar overrides, as do [`chordPlus` and the paired keyboard selectors](models.md), `vibrato` (cents or true for 12), `model`, `mode`, `hold`, `sync`, `kit`, `rhythmBank`, `bassLevel`, `level` and `octave`. Each bar inherits the root settings again. These defaults describe the OM-108 in studio mode.

| Field | Default | Choices |
|---|---|---|
| `voice` and `key` | omni1 and omni2 | Plate and keyboard voices. Choose `omni1 omni2 harp celeste piano guitar fm organ vibes banjo` |
| `main`, `sub`, `keySub` | 1, 0.31, 0.13 | Primary and secondary plate gains, then secondary keyboard gain |
| `sustain` | 1.15 | Positive multiplier for release and pulse decay. Try 0.6 to 3 |
| `pad` | 0.26 | Sustained chord gain. Set to zero to mute |
| `rhythm` | off | `rock1 rock2 slowrock country swing disco hiphop funk bossanova` in 4/4 or `waltz` in 3/4. See [the other studio styles](panel.md#vintage-profiles) and [OM-84 patterns](om84.md#rhythm-bank) |
| `drum` | 0.65 | Percussion gain. Try 0.25–0.45 under dialogue |

Preset 0 writes type 1 MIDI with 960 ticks per quarter note. Channels 1, 2, 3, 4, and 10 carry the main plate, chords, bass, secondary plate, and drums. Channels 5 and 6 carry the keyboard layers. General MIDI sounds approximate the audio. Retain the JSON, WAV, and skill version for recall. MP3 requires MPEG support in libsndfile. Omit `--mp3` if unavailable.
