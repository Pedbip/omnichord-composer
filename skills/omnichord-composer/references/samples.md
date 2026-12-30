# Make your own samples

For sound design, start with one note, button or hit. Audition it in a phrase, change one control at a time and keep the recipe with the score. Use a fresh output directory for each export. The generator needs Python and the skill dependencies. All sound sources are synthesized locally. No recordings, private profiles or downloads are required.

Run these commands in the skill directory. From the repository root use `python compose.py` in place of `python scripts/omni.py` and prefix asset paths with `skills/omnichord-composer/`.

```sh
python scripts/omni.py --make-bank pulse:A4 --out output/note
python scripts/omni.py --make-bank "button:F#m7" --out output/button
python scripts/omni.py --make-bank om84:49 --out output/cymbal
python scripts/omni.py --make-bank full --recipe assets/original-bank.json --out output/Omni-Original
python scripts/omni.py --make-bank loops --recipe assets/original-bank.json --out output/Omni-Original/loops
```

## What you can generate

| Selection | Files | Contents |
|---|---:|---|
| `full` | 1,596 WAVs | 1,455 individual pitches, 108 voiced buttons and 33 hits including variants |
| `om84` | 304 WAVs | Five core layers, 84 classic buttons and 19 kit sounds including variants |
| `buttons` | 108 WAVs | 12 roots across major, m, 7, maj7, m7, aug, dim, sus4 and add9 |
| `drums` | 33 WAVs | OM-84 and OM-108 kits. The five main OM-84 lanes use MIDI 36, 37, 38, 42 and 49 |
| `loops` | 50 WAVs and 50 MIDI files | Two bars of each reconstructed rhythm at 75, 98, 127, 142 and 186 BPM, with grid timing |
| A layer name | One file per pitch | Use `pulse`, `trem`, `steady`, `chord`, `bass` or any layer below |
| A specific sound | One WAV | Use `pulse:69`, `harp:C5`, `button:Dbmaj7` or `om108:38` |

The full bank covers 24 layers. The harp uses `pulse` and `trem` (MIDI 54–113). The keyboard uses `steady` (48–79). Bass covers 36–54 and chord tones cover 48–77. Each of the following covers 48–113.

```text
banjo brass celeste chimes flute fm guitar harp harp27 jazzorgan
marimba octaves organ pad piano steeldrum strings synth vibes
```

These are the renderer's layers and extensions. The physical OM-84 has 84 chord buttons. See [the instrument guide](om84.md) for the distinction between hardware controls and software features. The core voices use weighted harmonics and separate envelopes. The drum voices use oscillators and filtered noise. The loops use the [editable rhythm grids](../assets/om84-patterns.json). These sounds approximate an electronic chord harp. They are independent of the optional commercial recordings.

## Play and edit

```sh
python scripts/omni.py --score assets/tide-clock.json --stock --bank builtin --out output/generated --mp3
python scripts/omni.py --score assets/tide-clock.json --stock --bank output/Omni-Original --out output/from-wav --mp3
```

The first command generates sound during rendering. The second reads WAVs from a generated bank. You can also download [Omni Original](https://github.com/Pedbip/omnichord-composer/releases/download/v3.4.0/omni-original-v3.4.0.zip), extract it and pass the directory containing `bank.json`. Use v3 and leave `--profile`, `--calibrate` and `--samples` unset. Include `--stock` to skip all private calibration and timing. Without that flag, an available Omnidrums archive can still provide timing. A score can select synthesis directly with `"sampleBank":"builtin","calibration":"stock","recipe":{"brightness":0.92}`.

Copy the [recipe](../assets/original-bank.json) before editing. Pass `--recipe path/to/recipe.json` to `--make-bank` or `--bank builtin`. Omitted controls keep their defaults.

| Key | Default | Range and meaning |
|---|---:|---|
| seed | 84 | Integer from 0 to 4294967295 for percussion variations |
| brightness | 1 | 0.65–1.35, harmonic rolloff and drum noise color |
| decay | 1 | 0.45–2, decay multiplier for decaying voices and the five core hits |
| attack | 1 | 0.4–3, onset time multiplier for the five core pitched layers |
| tremoloHz | 5.6 | 1–12 Hz for the trem layer |
| tremoloDepth | 0.38 | 0–0.49 for the trem layer |
| gate | 1.6 | 0.25–6 seconds before release in exported pitched WAVs |

Keep `bank.json` beside the 48 kHz mono 24-bit WAVs. It stores the recipe and gain of each file. To customize a sound, replace its WAV under the same filename, preserve the format and match its peak level. An entry listed in the manifest must exist. Pitches outside a partial export, gates longer than the exported gate, alternate tunings and pitched notes with vibrato use synthesis as needed. A prevoiced button takes precedence over individual chord tones. Set `"recordedChords":false` to play the component tones. Loop files are for audition or DAW use. The renderer sequences hits directly so they follow tempo changes.

Deliver the requested WAVs and manifest together. Check for silence, clipping, clean releases and the expected pitch. For a song, also deliver its score and MIDI. Keep any user-supplied recordings, local timing data and private profiles out of shared banks.
