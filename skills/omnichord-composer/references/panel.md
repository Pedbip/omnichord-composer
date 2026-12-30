# Panel controls, MIDI output, and calibration

Program the panel by bar and by event in the JSON score. The skill renders the performance and can transmit a prepared sequence. Live gesture input would require a separate interface. See the [score reference](score.md) for notes and intensity, and the [panel](../assets/panel.json) and [drum kit](../assets/drum-kits.json) examples for complete scores.

## Performance controls

| Field | Behavior |
|---|---|
| `mode` | Default `studio` layers strumplate and keyboard. `manual` sustains chords. `auto` generates bass and chord accents from the rhythm. `keyboard` assigns the panel to melody and drums |
| `output` | Global `studio` adds stereo room sound. `line` produces dry mono, and `speaker` applies a small cabinet simulation in mono |
| `hold` | Defaults to true. In manual and auto, omit the next chord to retain the current one. Use `"chord":"-"` to clear it. When false, `chordLength` gives the key hold time in beats and defaults to 1 |
| `press` | Local beat of the new chord. Default zero. When delaying the chord, keep earlier beats clear of sweeps. Use one explicit chord per bar or [memory and pedal cues](om84.md#memory-buttons-and-pedal) to change several times |
| `sync` | False starts the beat immediately, even without a chord. True waits for a chord attack and carries the groove into the next bar. Disabled in keyboard mode |
| `instantOff` | Local stop time. In sync mode this silences the performance and clears the held chord. OM-84 chord modes also stop with direct rhythm start. In keyboard mode it triggers claps. Use line output to avoid a room tail |
| `sweeps` | Write gestures explicitly in manual and auto modes. An optional sixth value sets contact duration in beats. Try `[0,2,2,0,0.8,2]` |
| `voice`, `key` | In keyboard mode, key defaults to voice except on the OM-84, which defaults to `omni1`. Omit sweeps. Hold one key while tapping another in Omni 1 to hear the previous note resume. Notes may cross bars |
| `add9` | Global. `no3` uses degrees 1, 2, 5. `fifthFirst` uses 1, 5, 2. `no5` restores version 1’s 1, 3, 2. Contact order is estimated |
| `kit` | `om108` or `om84`. Each has 14 drum sounds with distinct envelopes, filtering, and tuning |
| `hits` | List of `[beat, MIDI drum number, intensity]`. An optional fourth value holds the contact for that many beats, repeating in eighth notes while the rhythm runs |
| `fill` | True adds a fill on the last beat. `bassLevel` sets automatic bass gain. Write `bass` in auto mode to override it or `"bass":[]` to mute it |
| `memory` | 51 slots on OM-84, otherwise up to 120. Use automatic bar advance or [pedal cues](om84.md#memory-buttons-and-pedal) |
| `vibrato` | Global depth in cents, default zero. Try 8–18 cents at 5.1 Hz |

Use [the timing guide](timing.md) for the relationship between tempo, beat positions, gates, rhythm cycles and real seconds. In manual and auto modes, layer `melody` over the OM-84 by using `memory`. For pedal playback keep `hold:true` and omit `press`, `chord` and `chordLength` throughout the score.

For a drum-only introduction use `"mode":"manual","sync":false` with the desired `rhythm` and empty bars before the first chord. For harp alone use an active chord, `"pad":0,"rhythm":"off"` and explicit sweeps. To hear chord buttons alone omit the sweeps and bring `pad` back up. A blank chord releases the harmony and leaves a running beat intact.

Manual `hits` use MIDI 36 kick, 37 rim, 38 snare, 39 clap, 41 floor tom, 42 closed hat, 45 low tom, 46 open hat, 48 high tom, 49 crash, 54 tambourine, 62 conga, 70 maracas and 75 claves. In the OM-84 panel bank, 37 serves as a click and 49 as the long cymbal. Another hat on 42 or 49 closes it. See [cymbal articulation](om84.md#cymbal-articulation).

Start each event before the end of its bar. The last note can ring across the boundary. Keep all attacks in a sweep within the same bar. Use studio mode to overdub parts that the hardware cannot play simultaneously. Choose a rhythm for automatic accompaniment. Without one, the chord sustains.

## Vintage profiles

`model` selects a starting voice, secondary layer, and drum kit. Other voices remain available for hybrid arrangements. All profiles share the OM-108-based note mapping and controls. They do not emulate each model’s firmware.

| model | Starting point | Suggested voices |
|---|---|---|
| `om27` | Single harp and classic kit | `om27` |
| `om36`, `om84` | Pulse, with a secondary layer by default on the 84 | `om84` |
| `om100`, `om200m` | Guitar | `guitar piano banjo jazzorgan flute organ chimes brass vibes synth` |
| `om150`, `om250m`, `om300` | Single pulse | `om84 guitar harp banjo strings piano organ celeste marimba steeldrum` |
| `om108` | Omni 1 with tremolo | Ten voices from the manual |

The [ten modern selectors](score.md#where-controls-belong) and `om27 om84 strings marimba steeldrum flute brass jazzorgan chimes synth` form the 20 valid `voice` and `key` choices. Internal sample names like `pulse` and `steady` belong to [sample generation](samples.md). A profile name such as `om108` selects a model, not a voice.

In addition to the ten modern rhythms, use `rock3 march blues jazz latin samba bluegrass foxtrot tango` in 4/4. These studio arrangements are available with `rhythmBank:"studio"`. OM-84 defaults to [reconstructed panel rhythms](om84.md#rhythm-bank) and enables sync by default in auto mode. Fills and kit changes work across profiles.

## MIDI

`preset` sets the file routing. Choose 0 for seven editable GM parts and notes 0–127. With the Omni 1 or 2 keyboard, the secondary layer drops out where its upper octave would exceed 127. The primary pitch stays intact.

Hardware-style presets accept notes 12–120, use a fixed velocity, and omit program changes. Preset 1 sends channels 1–3, preset 2 sends 1–4, preset 3 sends 1–4 and 10, and preset 4 sends only 1. Keyboard and plate share channel 1. Presets 2 and 3 duplicate the notes on channel 4 for an external voice. Omni 1 sends all pressed keys even when local playback is monophonic. [Suzuki MIDI routing](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Play_function_En/Play_function_En-29.htm)

`volumeCC` and `decayCC` default to false. Enable them to send CC7 per channel and CC72 and CC75 on the plate voices. With decayCC off, hardware presets add a release proportional to sustain. Control values and fixed velocity 96 are approximations. Adjust levels at the receiver. The MIDI file omits fine tuning, samples, and room effects.

Add `--dry-midi` to preview transmission in the generated `.midi.txt` log. The clock sends 24 pulses per quarter note. Start and Stop follow the rhythm. Preset 4 excludes all three messages. Active Sensing runs every 250 ms unless `"activeSense":false`. Real-time messages stay outside the .mid file. Live transmission uses preset 1 when the file uses studio routing. Set the desired preset explicitly in the score.

For a requested hardware or virtual output, install `python-rtmidi` with `python setup.py --midi` at the repository root. Use the environment’s Python to list outputs with `python -c "import mido; print(mido.get_output_names())"`. Add `--port "exact name"` to render and transmit. Dry mode takes precedence. Timing depends on the computer clock and may have jitter. The OM-108 has MIDI OUT, so choose another MIDI receiver as the destination.

## Calibrate from your own recordings

For the Dehli Musikk Omni-84 WAV layout see [model-specific calibration](fidelity.md#model-specific-om-84-references). For your own instrument, record dry, isolated notes, one layer at a time. Capture at least 1.5 seconds per note in several registers. Hold contact, avoid clipping, and set sustain to 1 for comparison. Name the files after the internal voice and MIDI note, such as `pulse_57.wav`, `pulse_69.wav`, `pulse_81.wav`, and `trem_69.wav`. See `VOICES` and `LEGACY` in omni.py. Use a dedicated folder containing only the reference notes.

Run the following from the skill directory using the environment’s Python.

```sh
python scripts/calibrate.py notes --a4 440 --out profile.json
python scripts/omni.py --score assets/panel.json --profile profile.json --out output/check --mp3
```

In v3, `--calibrate notes` performs the same analysis in memory. The calibrator estimates fundamental frequency, attack, decay, harmonic amplitudes during the attack and body, relative phase, and modulation when detectable. Rendering interpolates adjacent profiles by semitone. It blends harmonic levels on a logarithmic scale and follows the shorter arc for phase. The requested tuning stays in effect. Outside the measured range it uses the closest endpoint. Legacy profiles with a single set of amplitudes remain supported. This method works best with harmonic voices. Decay estimates depend on how long the note was held.

## Play recorded notes directly

Use `--samples notes` with dry A440 WAV files named as above. Trim leading silence and capture the full decay. Playback selects the strongest channel and converts to 48 kHz. Each note uses the closest sample within `sampleRange` semitones, default 3. The lower note wins ties. Tuning and vibrato apply during playback. Samples end at the recorded duration or the gate plus release, whichever comes first. Remaining notes use the supplied profile or internal synthesis. For v2, only exact sample matches at A440 with vibrato off are supported.

See [sound sources and signal path](fidelity.md) for button recordings, cabinet responses and level-matched comparisons.
