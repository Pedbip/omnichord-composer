# Native synthesis and fidelity

## Choose a reference

Set `"model":"om84","panelOnly":true,"mode":"manual","output":"line"` for a dry System Two comparison. Write the sweeps explicitly. Compare the same notes, gate times, level and release before comparing complete arrangements. See [model evidence](models.md) for the other instruments.

## What actually plays

The default v4 engine generates audio at 48 kHz. It has no recorded note bank, waveform dump, user profile or archive discovery. The optional `--ir` effect accepts an explicitly selected cabinet impulse response with speaker output. It is independent of all instrument voices.

- **Harp, keyboard and bass.** The classic electronic voices use smooth curves across pitch for odd and even harmonics. Their spectral balance changes between attack and body. The second harp layer has a shared tremolo clock. The OM-27 has its own divider model.
- **Chords.** A low root and upper notes share a shaped envelope. Use `buttonVoicing:false` for independent component tones. MIDI carries the arranged upper notes. The OM-27 has a held divider chord, also used for the later vintage selector with no running rhythm.
- **Percussion.** Oscillators and filtered noise provide drum sounds. The [OM-84 patterns](om84.md#rhythm-bank) build on [Chordian's CC0 grids](https://github.com/Jan125/pb.chordian/tree/018dac494ddf3cfecb677b8fc4d2e412c765bc52/_patterns/default). Cymbal decay depends on the rhythm, speed and next stroke. A small sequencer delay after the downbeat decreases over time and never exceeds 12 ms.
- **Color and output.** Digital families use estimated bandwidths. Choose `line` for mono, `speaker` for a simulated cabinet or `studio` for stereo and room sound. The nonlinear output and speaker filters are estimates.

## OM-84 comparisons

The baseline is the bundled v3.4.1 sound with external files disabled. The new column uses v4 synthesis. Values in dB are median absolute errors. Lower values indicate a closer fit to the selected metric.

| Test | v3.4.1 | v4 |
|---|---:|---:|
| Harmonic levels at 5–85 ms | 5.55 dB | 0.37 dB |
| Harmonic levels at 180–400 ms | 4.86 dB | 0.38 dB |
| Relative energy in ten chord bands | 6.34 dB | 0.75 dB |
| Cymbal band levels | 1.96 dB | 1.39 dB |
| Cymbal envelope | 4.74 dB | 4.54 dB |
| Shared drum attacks more than 5 ms apart, out of 1,780 | 519 | 202 |

The isolated-note check used 171 notes from [Dehli Musikk Omni-84](https://benjamindehli.github.io/Omni-84/). It compared partials 2–32 relative to the fundamental, retaining reference levels of at least −40 dB. The v4 95th percentile errors were 6.28 dB at attack and 3.54 dB during the body. The tremolo layer remains less accurate at onset.

The chord check compared both engines against the 84 Dehli Musikk chord recordings before the final output stage. The legacy engine used [beepcreep’s button recordings](https://freesound.org/people/beepcreep/packs/10882/). The ten band levels were normalized to total energy across 70–6000 Hz after a Hann window from 50 to 550 ms. Band edges in Hz were 70, 180, 350, 550, 850, 1200, 1800, 2400, 3100, 4200 and 6000.

The percussion check used 50 [Omnidrums](https://jakelipiec.gumroad.com/l/omnidrums) loops across ten rhythms and five tempos, including 1,660 positions with cymbals. Each position can include other drum sounds. The envelope still differs by several dB. The same reference material informed tuning and measurement. These are in-sample comparisons. They cannot predict the exact response of a different physical unit or establish perceptual identity. They do not measure the other eight models.

## Listening tests and migration

Run `python scripts/compare.py --score assets/last-train.json --out output/comparison` to compare legacy v2 and native v4 with identical MIDI and matched loudness. This listening test uses a different baseline from the table.

In older scores `engine:"v3"` selects the modern native engine, `recordedChords` aliases `buttonVoicing` and `rhythmTiming:"auto"` or `"tape"` selects native timing. `--stock` requests grid timing. Remove sample or profile paths. The independent [exporter](samples.md) can still produce WAV files for other software.
