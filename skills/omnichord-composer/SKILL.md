---
name: omnichord-composer
description: Compose, edit and render original Suzuki Omnichord music in Python, or explain how to play and program the instrument. Use for OM-27, OM-36, OM-84, OM-100, OM-200M, OM-150, OM-250M, OM-300 and OM-108 controls, tempo changes and scene sync, rhythm and bass patterns, chord buttons and memory, pedal cues, strumplate gestures, keyboard, timbres, tuning, harmonics, native synthesis and sample export, MIDI routing and Stylophone or synth duets. Supports editable JSON scores and WAV, MP3 and MIDI output.
---

# Omnichord Composer • v4.1.0

For a playing question, identify the model and explain the relevant physical controls and their score equivalents. For a composition, choose the musical gestures and timing that serve the request. Preserve existing score choices when editing. The engine shares controls across models. Distinguish documented panel behavior, reconstructed sounds and software extensions.

## Choose a playing setup

Read [the nine models](references/models.md) and run `python scripts/omni.py --models` when matching an instrument. **Default to the selected model’s panel.** Leave `panelOnly` unset or use `"panelOnly": true`. The default model is OM-108. Keep the requested model and choose supported chords, voices, rhythms and keyboard controls. If a passage cannot be played, explain the limitation and give a playable alternative.

When the user wants creative freedom, cross-model sounds or an explicit hybrid, set `"panelOnly": false` in the saved score or just the affected bars. Preserve existing explicit choices when editing. Never silently disable panel checks to clear an error. For a one-off audition use `--creative` or `--panel-only`. Both flags override every bar without editing the input. Studio mode alone keeps panel checks enabled.

For a tour use [Nine Panels](assets/nine-panels.json). Explain when a family shares an engine. Only the OM-84 has recording-based error measurements.

| Intent | How to program it |
|---|---|
| Classic OM-84 | Set `"model":"om84","mode":"manual","output":"line"`. Write `sweeps` explicitly. Use `auto` with a [panel rhythm](references/om84.md#rhythm-bank) for bass movement and chord accents. |
| OM-108 or older model | The default is `om108`. See [nine profiles, mode controls and kits](references/panel.md) and [voice pairs and button combinations](references/omnichord.md). Choose `model` for defaults, `voice` for the plate, `key` for the keyboard and `kit` for percussion. |
| Held chord, chord changes or rests | In manual or auto mode use `hold`, `press` and `chordLength`. Use `"-"` for a blank chord. For several changes per bar use [memory and pedal](references/om84.md#memory-buttons-and-pedal). One `pedal` field switches the whole score to memory cues. |
| Strum or tap | With an active chord, use `sweeps` with `[beat,first,last,spread,level,optionalGate]`. Contacts run 0–12. Reverse the indices to sweep back, repeat one index for a tap, add the sixth value to hold. Shape the release with `sustain` and balance `main` and `sub`. |
| Melody with or without chords | Use `keyboard` for melody and percussion, `studio` for independent overdubs or OM-84 memory for melody over stored chords. OM-84 `key:0` through `key:19` map to C4–G5. Omni 1 resumes the previous held key. See [score fields](references/score.md). |
| Rhythm, intro, break or ending | Pick `rhythmBank` for the pattern and `kit` for the sounds. Use `sync:false` to start drums before the chord, `sync:true` to wait. Use `bass` for a written line, `hits` for manual drums and `fill` for a variation. Check [Instant Off and its keyboard exception](references/panel.md#performance-controls). |

For a classic cue, consider the 84 OM-84 chords, including the combined rows for sevenths, diminished and augmented chords. The OM-108 selection adds sus4 and add9 for 108 choices. Use [the 13-contact table](references/strumplate.csv) for pitches in playing order and [the tuning table](references/frequencies.csv) for Hz. `transpose` moves the harmony, plate and bass by −6 to +6 semitones. Transpose the written melody separately. `octave` shifts the keyboard. Integer `a4` from 434 to 446 Hz tunes audio.

## Plan time before writing notes

- Read [timing and scene sync](references/timing.md) for a specific length, tempo change, edit point, meter or synchronized duet. Set a starting `bpm` (20–300, default 90), a bar's `bpm` for a step, `endBpm` for a ramp over that bar and `tempoMap` for mid-bar steps. Count bars and quarter-note beats from zero.
- Choose one meter per score. Use `4` for common time, `3` for Waltz and `"6/8"` for native OM-84 Blues and Swing. In 6/8, two dotted-quarter pulses land at 0 and 1.5. Convert a dotted-quarter BPM to engine BPM by multiplying by 1.5.
- For the ten OM-84 rhythms, allow two bars per native cycle. Tempo changes preserve phase. Changing styles restarts the pattern. See [Tide Clock](assets/tide-clock.json) for ramps, pedal cues and style changes.
- Keep `rhythmTiming` at `native` for slight panel drum offsets. Choose `grid` for strict placement. Check [the recording comparisons](references/om84.md#drum-loop-comparison).
- Use `omni.arrange(score)` to check the timing of actual events. Count the release in the requested duration. `seconds` sets the end of the file and can cut notes. It never stretches a performance.

## Choose the sound and workflow

- **Standard render.** Use native v4. Every voice, button and hit is synthesized. No sample library or automatic discovery is needed. See [the measurements and limits](references/fidelity.md).
- **Custom sounds.** Follow [the export guide](references/samples.md). Use `--make-bank pulse:A4` for a note, `--make-bank full` for 29 pitched layers, buttons and drums, or `--make-bank loops` for rhythms. Save the [recipe](assets/original-bank.json) and manifest. To use that sound in a score, pass `--recipe`. Layer names and panel selectors are separate lists.
- **Timbre and space.** Choose `line` for dry mono, `speaker` for cabinet simulation or `studio` for stereo room sound. Performance `mode` and audio `output` are independent. See [spectrum measurements](references/spectrum.csv) and [the signal path](references/fidelity.md#what-actually-plays).
- **MIDI.** See [routing, clock and control changes](references/panel.md#midi). Preset 0 exports editable parts. Use `--dry-midi` for a transmission preview on a solo score. Open `--port` or `--pedal-in` only for a requested, named device. Pedal capture precedes rendering. MIDI carries note events and timing, with approximate GM sounds.
- **Stylophone and synths.** Read [the duet guide](references/duets.md) and [Signal Lights](assets/signal-lights.json). Keep one tempo map. A synth can follow `chords`, `root`, `plate` or `bass` without a stylus track. Check the mix, two stems and combined MIDI. Use `--export-stylophone` for score exchange or `--stylophone-score` to import. Keep the tempo sidecar with variable-speed exports.

## Render and check

Write an original [JSON score](references/score.md) or revise a copy of the supplied piece. See [studio gestures](assets/fireflies-on-the-porch.json), [panel controls](assets/panel.json), [kit hits](assets/drum-kits.json) and [vintage voices](assets/vintage-voices.json). The seed varies performance detail. A different composition needs different notes and gestures.

Use Python 3.10+ with `scripts/requirements.txt`. Prefer the project’s `.venv-omnichord` when present. Run from the skill directory or substitute absolute paths. In the repository, `python compose.py` wraps `scripts/omni.py`. Use fresh output names.

```sh
python scripts/omni.py --score scene.json --out output/scene --mp3
python scripts/omni.py --demo --out output/voices --mp3
python scripts/omni.py --tables --out output/tables
python scripts/compare.py --score scene.json --out output/comparison
python scripts/verify.py output/audit
```

Check duration, edit points, MIDI tempo and meter, channels, peaks and final release. Listen to the densest passage and ending when playback is available. Deliver the requested audio, editable score and MIDI as appropriate. Mention relevant assumptions and distinguish measured results from synthesis estimates.
