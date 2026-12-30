---
name: omnichord-composer
description: Compose, edit, and render original Suzuki Omnichord-inspired soundtracks in local Python. Use for variable BPM, OM-84 rhythms and chord memory, electronic chord harp and strumplate arrangements, Stylophone Composer duets, synth routing from Omnichord chords or sweeps, generating custom sample banks, isolated notes, chord buttons and drum loops, hybrid sample playback, timbre calibration, Omni 1 and 2, voice demos, OM-108 note and tuning questions, and JSON, WAV, MIDI, or MP3 exports.
---

# Omnichord Composer • v3.4.0

For custom samples, a self-contained instrument or a project without commercial libraries, read [the sample guide](references/samples.md). Use `--stock --bank builtin` for synthesis, `--make-bank full` for 24 pitched layers, buttons and drums, and `--make-bank loops` for the rhythm library. Start with a single sound such as `--make-bank pulse:A4`. Keep the [recipe](assets/original-bank.json) and manifest with the WAVs. Use `--bank path/to/bank` to play them. Describe them as original synthesis.

For an OM-84 cue, read the [System Two guide](references/om84.md) and [Tide Clock](assets/tide-clock.json). Choose `model:"om84"` with `mode:"auto"` for the ten reconstructed grooves, or `manual` for held buttons. Give the panel rhythms their full cycles. For tempo changes set `bpm` and `endBpm` on bars or `tempoMap` on the score. Time the result with `arrange`. For OM-84 Blues or Swing use `"meter":"6/8"` with three quarter-note units per bar. Use `"meter":3` for Waltz. Read [the rhythm audit](references/om84.md#drum-loop-comparison) for the 50 Omnidrums references. Leave `rhythmTiming` at `auto` for tape timing when available and grid otherwise. Use `grid` for exact sync or `tape` to require the archive. Never distribute the source recordings or personal profiles. Drum-only tests do not validate the walking bass or organ. Use `pedal` events for memory playback and request a named MIDI input only when the user wants physical capture. Explain which recordings loaded. See `scripts/harmonics.py` for checking a private calibration.

For joint music with Stylophone or its synths, read the [duet guide](references/duets.md) and [Signal Lights](assets/signal-lights.json). Use one timeline. Let a synth follow `chords`, `root`, `plate` or `bass`, or write independent tracks. For synth-only music with the harp, omit the stylus track. Run the usual render command and check the combined MIDI and the two stems. To exchange a plain partner score without rendering, add `--export-stylophone`. Use `--stylophone-score` to import the other agent’s JSON.

Use v3 with automatic local calibration by default. If the user has the official Omni-84 DecentSampler ZIP in Downloads, setup or first render measures it once. For a custom location use `python scripts/local_profile.py "path/to/library.zip"` from the skill directory. Check whether the renderer reports the local profile or stock voices before describing the sound. Use `--stock` for a deliberate comparison. Keep third-party samples and the user's private measurements outside the distributed skill.

Start with the bundled v3 engine. Read the [sound and calibration guide](references/fidelity.md) when matching hardware, comparing engines or working with recordings. For a vintage two-layer cue, use `"model":"om84","mode":"manual","output":"line"` and explicit sweeps. Choose `speaker` for a small cabinet sound or `studio` for stereo. See [After the Last Train](assets/last-train.json) for a complete example. The 84 recorded chord buttons come from an unspecified model. Harp oscillators and cabinet filtering are approximations. Avoid claims of a verified hardware match.

For panel modes, kits, vintage sounds, MIDI transmission, and isolated note measurements, see [Panel and calibration](references/panel.md). For a hardware-like sound, use line output and a panel mode. For authorized Omni-84 DecentSampler WAVs, use [the local importer](references/fidelity.md#model-specific-om-84-references). Physical calibration requires recorded notes.

To create a cue, write a JSON score in the delivery folder and run `scripts/omni.py`. Read the [score reference](references/score.md) and see the [original example](assets/fireflies-on-the-porch.json) for gesture combinations. Compose new material unless revising an existing piece. The seed varies the performance. The score defines the composition.

- Establish the duration, mood, edit points, and space for dialogue. If details are missing, choose a musical arc and mention the choices when delivering the work.
- For a classic sound, start with `omni1` and adjust `sub`. Alternate short sweeps, single taps, and rests. Save a broad sweep for a scene change. Use `omni2` to add strings.
- For voices, hardware limits, and frequencies, read the [instrument guide](references/omnichord.md). Distinguish documented behavior from synthesis estimates.
- Use Python 3.10+ with `scripts/requirements.txt`. Look for `.venv-omnichord` in the project first. If needed, create a local virtual environment and run `python -m pip install -r "<skill>/scripts/requirements.txt"` with that environment’s interpreter.
- Substitute the skill directory for `<skill>` below. The renderer creates the output folder. Use a fresh filename to preserve earlier versions.

```sh
python "<skill>/scripts/omni.py" --score scene.json --out audio/scene --mp3
python "<skill>/scripts/omni.py" --demo --out audio/voices --mp3
python "<skill>/scripts/omni.py" --tables --out tables
python "<skill>/scripts/verify.py" audit
python "<skill>/scripts/compare.py" --score scene.json --out audio/comparison
```

Check duration, channels, peaks, and the final release. Listen to the densest passage and the ending when playback is available. Deliver audio, MIDI for editing, and the JSON score when useful. MIDI uses approximate GM programs and does not embed the synthesized audio.
