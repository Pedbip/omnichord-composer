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
| `full` | 1,926 WAVs | 1,785 individual pitches, 108 voiced buttons and 33 hits including variants |
| `om84` | 304 WAVs | Five core layers, 84 classic buttons and 19 kit sounds including variants |
| `buttons` | 108 WAVs | 12 roots across major, m, 7, maj7, m7, aug, dim, sus4 and add9 |
| `drums` | 33 WAVs | OM-84 and OM-108 kits. The five main OM-84 lanes use MIDI 36, 37, 38, 42 and 49 |
| `loops` | 50 WAVs and 50 MIDI files | Two bars of each reconstructed rhythm at 75, 98, 127, 142 and 186 BPM, with grid timing |
| A layer name | One file per pitch | Use `pulse`, `trem`, `steady`, `chord`, `bass` or any layer below |
| A specific sound | One WAV | Use `pulse:69`, `harp:C5`, `button:Dbmaj7` or `om108:38` |

The full bank covers 29 layers. The harp uses `pulse` and `trem` (MIDI 54–113). The keyboard uses `steady` (48–79). Bass covers 36–54 and chord tones cover 48–77. Each of the following covers 48–113.

```text
banjo brass celeste chimes flute fm guitar harp harp27 jazzorgan
marimba octaves organ pad piano steeldrum strings synth vibes
trumpet harmonica electricbass humanvoice calliope
```

These are the renderer's layers and extensions. The physical OM-84 has 84 chord buttons. See [the instrument guide](om84.md) for the distinction between hardware controls and software features. The core voices use weighted harmonics and separate envelopes. The drum voices use oscillators and filtered noise. The loops use the [editable rhythm grids](../assets/om84-patterns.json). These sounds approximate an electronic chord harp. They are independent of the optional commercial recordings.

## Edit and render

Copy [the recipe](../assets/original-bank.json) and pass `--recipe path/to/recipe.json` for an export or a performance. A score may also contain `recipe`. Adjust one control at a time. The core voices have brightness, attack and decay shaping. The second harp layer adds tremolo at 5.1 Hz with a default depth of 0.36. The export gate sets the held duration of isolated notes. In a score, gestures determine gate length.

```sh
python scripts/omni.py --score assets/tide-clock.json --recipe assets/original-bank.json --out output/generated --mp3
```

Use the exported WAVs in a DAW. Keep `bank.json` with the files for the gains and recipe. The renderer generates its own sounds from parameters and never loads the WAV bank.
