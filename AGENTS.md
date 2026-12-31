# Composing with Omnichord Composer

For sound, chord, or composition requests in this repository, read [the skill](skills/omnichord-composer/SKILL.md). Maintain the source in `skills/omnichord-composer/`. The installer creates additional copies for agent discovery.

## From a brief to a recording

1. Identify the duration, mood, scene changes, and space needed for dialogue. Choose sensible defaults for unspecified details and explain those choices in the delivery. Keep project documentation and examples in English.
2. If `.venv-omnichord` is missing, run `python setup.py` in the repository root. The first installation downloads dependencies. Project use does not require a user-wide installation.
3. Write an original JSON score using the [score reference](skills/omnichord-composer/references/score.md) and [panel guide](skills/omnichord-composer/references/panel.md). Write a new phrase for each original cue. Preserve the source score when revising an existing piece. Choose an unused filename under `output/`.
4. Render with `python compose.py --score output/scene.json --out output/scene --mp3`. The score stores the events. The seed controls subtle performance variations. Changing it alone leaves the composition intact.
5. Check the exported files, actual duration, final release, edit points, and peak. Share the audio, MIDI, and JSON. Keep dense sweeps away from spoken lines.

## Multi-instrument sessions

For combinations of Handpan, LIVEN Ambient, Kaossilator, Chiptune, Handmusic, Seaboard, Theremin, Stylophone and Omnichord, read the [ensemble guide](skills/omnichord-composer/references/ensemble.md). Run `python compose.py --companions` and read the selected engines' own instructions. Keep native scores, one bar plan and a clear lead for each phrase. Route any guest's attacks to a Stylophone synth with `followPart`. Preserve the shared MIDI ports, audio stems and credits. Check tempo compatibility before committing to a ramp. See [Night Crossing](skills/omnichord-composer/assets/night-crossing.json).

## Stylophone and synth collaboration

Read the [duet guide](skills/omnichord-composer/references/duets.md) and [example](skills/omnichord-composer/assets/signal-lights.json) for joint cues. Keep one tempo map, meter, tuning and ending. Use synth followers to avoid rewriting changed chords, and hand-write independent stylus phrases. Deliver the joint JSON, mix, two stems, combined MIDI and expanded partner score. Use a trusted installed companion or specify its checkout with `--stylophone-dir`. An absent companion still permits score export with `--export-stylophone`.

## Original sample banks

Read [the sample guide](skills/omnichord-composer/references/samples.md) for independent sound design. Generate a single layer or use `python compose.py --make-bank full --out output/Omni-Original` and `python compose.py --make-bank loops --out output/Omni-Original/loops` for a complete library. Deliver the recipe and manifest. The instrument uses native synthesis. Generated WAVs are for export.

## Choose an instrument

Check `python compose.py --models` and [the model guide](skills/omnichord-composer/references/models.md) for panel constraints, sound families and references. Keep the default `"panelOnly": true` and the requested model. Use `"panelOnly": false` for requested creative freedom or cross-model arrangements. Honor explicit score settings during revisions. Avoid automatic fallback when a panel check fails. Keep third-party recordings outside the project.

## OM-84 and variable tempo

Read [timing and scene sync](skills/omnichord-composer/references/timing.md) for time conversions, ramps, meter and edit points. Read [the OM-84 guide](skills/omnichord-composer/references/om84.md) and [Tide Clock](skills/omnichord-composer/assets/tide-clock.json). Prefer the ten reconstructed panel patterns on this model. Describe the Chordian source and the Omnidrums recording checks. For OM-84 Blues and Swing choose `"meter":"6/8"`. Use `bpm` for a step, `endBpm` for a ramp and `tempoMap` for mid-bar changes. Compare actual audio and MIDI length. Open a MIDI pedal input only at the player’s request.

## Choosing the sound

- Read the [v4 sound guide](skills/omnichord-composer/references/fidelity.md) for reference matching and measurement limits. For a classic sound, try `omni1` with `sub` at 0.30, a short sweep, two taps, and a rest. Set `output` to `line` for dry mono. Write explicit `sweeps` in manual and auto modes.
- For nostalgia, try `omni2` with soft strings. For suspense, start sparsely and save a reverse sweep for the dramatic turn.
- Calculate the tempo before filling the bars. For variable tempo use the arranged clock. Eight bars of four beats in 30 seconds with a two-second tail require 68.5714 BPM. Use `seconds` to set the final length. It does not stretch the notes.
- Treat synthesis as an approximation. Only describe measurements of physical units when supported by recordings.
- Use `--dry-midi` to inspect transmission without contacting a device. Reserve `--port` for an explicitly requested destination.

For level-matched comparisons, run the project interpreter on `skills/omnichord-composer/scripts/compare.py --score output/scene.json --out output/comparison`. Use a new destination. Keep the generated MIDI check enabled.

Run `python setup.py --test` after engine changes. It checks the chords, strumplate, tuning, drums, modes, and MIDI routing and generates a short cue in `output/test/`.
