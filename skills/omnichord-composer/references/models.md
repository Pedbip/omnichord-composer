# Choosing a Suzuki Omnichord

The library covers the nine OM models on [Suzuki’s timeline](https://www.suzuki-music.co.jp/special/omnichord_om-108/en/index.html). Color editions use their parent panel. The PC-27, OH Organettes and QC-1 QChord belong to other product lines.

Run `python scripts/omni.py --models` for the exact selector names, rhythm choices, chord roots, suffixes, memory limits, keyboard options (`keyboardVoices`) and physical MIDI output flags. Use `model` globally or per bar. Case and hyphens are optional. See [Nine Panels](../assets/nine-panels.json) for a tour.

```json
{
  "model":"OM-27", "panelOnly":true, "mode":"auto", "output":"line",
  "bpm":108, "rhythm":["rock","latin"],
  "bars":[
    {"chord":"Eb7","sweeps":[[0,0,4,0.42,0.76]]},
    {"chord":"Bb","sweeps":[[1,5,1,0.71,0.62]]}
  ]
}
```

## Reading the panel

`panelOnly` defaults to `true` from v4.1. It checks chord families, voice and rhythm names, keyboard availability, memory and transposition. Studio mode allows overdubs. The shared 13-contact mapping, editing controls, MIDI export and tempo automation remain available to all profiles. The check does not enforce every switch interaction or the exact polyphony, pitch layout or transport of each hardware revision.

For creative combinations, use `"panelOnly": false` at the score root or on individual bars. For example, a studio score can use the OM-27 harp, FM keys and funk rhythm together. The next bar inherits the root setting again. A held chord must fit the next panel if checks resume. Use `--creative` or `--panel-only` to override every bar of one render. The engine always checks valid sound names, event timing and model-specific memory limits.

| Model and source | Performance choices | Sound reconstruction |
|---|---|---|
| [OM-27](https://www.omnichord-heaven.com/downloads/manuals/om-27/OM-27_Owners_Guide.html) | Eb Bb F C G D A E B with major, minor or dominant 7. Six rhythms. Combine four-beat rhythms as an array. | `om27` uses an odd-harmonic divider, register weighting, a sustained chord and five percussion lanes. |
| [OM-36](https://www.omnichord-heaven.com/downloads/manuals/om-36/OM-36_Owners_Guide.html) | 36 physical buttons, 84 chord choices including combinations. Ten rhythms. | The `om84` selector plays one layer. It shares the System Two grids and percussion. |
| [OM-84](https://www.omnichord-heaven.com/downloads/manuals/om-84/OM-84_Operation_Manual.html) | 84 chords, 51 memory slots, pedal, transposition and melody keys. | `om84` plays two independently adjustable layers. See [timing and rhythms](om84.md). |
| [OM-100 and OM-200M](https://www.omnichord-heaven.com/downloads/manuals/om-100-om-200m/OM-100_OM-200M_Owners_Guide.html) | Ten voices and ten rhythms. Both use 84 chord choices following the combined guide, pages 7–8. Some summaries count 36 individual buttons on the 100. Only the 200M adds 80 slots, keyboard, transposition and MIDI. | Both use the same early digital family, with a narrower estimated bandwidth than later models. Identical parts may sound identical. |
| [OM-150 and OM-250M](https://www.omnichord-heaven.com/downloads/manuals/om-150-om-250m/OM-150_OM-250M_Operation_Manual.html) | Revised ten voices and rhythms. The 250M adds 120 slots, separate keyboard voices, transposition and MIDI. | Both share the revised palette. Select `om84` with rhythm off for the sustained vintage chord. |
| [OM-300](https://www.omnichord-heaven.com/downloads/manuals/om-300/OM-300_Operation_Manual.html) | 84 chords, 120 slots and the later melody keyboard. | A brighter filter and occasional light drum strokes approximate the [revised voicing](https://www.omnichord-heaven.com/models/om300.html). |
| [OM-108](https://www.omnichord-heaven.com/downloads/manuals/OM-108_Owners_Guide.html) | 108 chord choices including sus4 and add9, ten styles, fourteen drum triggers and four MIDI presets. | [Ten pairs](omnichord.md) approximate the analog and digital voices. Adjust `main` and `sub` independently. |

On OM-250M and OM-300 use `"section":"intro"` or `"section":"ending"` on a bar with a running rhythm. The fills are original approximations. The OM-150, OM-250M and OM-300 also offer `"chordPlus":true` with `"mode":"auto"` and a running rhythm. Short offbeat chord replies approximate the enhanced backing while the drums continue unchanged.

The OM-200M shares the same selector for melody and plate. On the OM-250M and OM-300, selecting `key` automatically picks its paired plate voice. With `panelOnly:true` use the correct pair if specifying both. The manuals disagree on two positions. Page 17 lists vibes and flute. The page 24 specification calls those positions marimba and calliope. Both choices are available for those two buttons.

| Melody key | Plate |
|---|---|
| `organ` | `om84` |
| `banjo` | `guitar` |
| `trumpet` | `harp` |
| `harmonica` | `banjo` |
| `piano` | `strings` |
| `electricbass` | `piano` |
| `humanvoice` | `organ` |
| `vibes` or `marimba` | `celeste` |
| `flute` or `calliope` | `marimba` |
| `steeldrum` | `steeldrum` |

For a three-channel hardware-style arrangement start with [MIDI preset 1](panel.md#midi). The MIDI file cannot carry the synthesis itself.

## What the diagrams establish

The [service archive](https://www.omnichord-heaven.com/service/schematics.html) covers four of these models in three drawings. See the [manual index](https://www.omnichord-heaven.com/owners_guides.html) for the remaining panel evidence.

- The [OM-27 drawing](https://www.omnichord-heaven.com/service/OM-27_schematics.pdf) shows divider and gating stages. The 33, 24, 18 and 10 kΩ groups inform the register weighting. The envelope and weighting curve are estimates.
- The [OM-84 drawing](https://www.omnichord-heaven.com/service/OM-84_schematics.pdf) separates pitched and percussion paths. The engine shapes the drum noise, voice harmonics and output independently. See [recording comparisons](fidelity.md).
- The [OM-100 and OM-200M drawing](https://www.omnichord-heaven.com/service/OM-100.pdf) documents control scanning and digital sound circuitry. The presets are generated mathematically. Neither the original wave ROM nor firmware was extracted.

Only the OM-84 has been compared here against isolated hardware recordings. Other profiles follow panel documentation and estimated voicing. Family filters, rhythm variations and speaker response need independent recordings for further verification.
