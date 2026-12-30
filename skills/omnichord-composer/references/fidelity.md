# Omnichord Composer | Sound, sources and limits

## Choose a reference

Use `"model":"om84","mode":"manual","output":"line"` for a dry, two-layer vintage performance. Use `"model":"om27","recordedChords":false` for the earlier single-layer approximation. The OM-108 supplies the nine chord families, MIDI behavior and control vocabulary. These presets share one performance engine. They do not enforce the button count of each historical panel.

For [After the Last Train](../assets/last-train.json), the first bar exposes the harp, the second introduces the chord buttons and the third adds swing and a separate bass line. The whole cue lasts 30.286 seconds. From the installed skill directory, use the Python interpreter containing the requirements.

```sh
python scripts/compare.py --score assets/last-train.json --out output/train
```

This historical comparison turns off automatic calibration. The comparison checks byte-for-byte MIDI equality, renders three mono files and matches their integrated loudness to a common target of −20 LUFS or lower for peak headroom. It estimates peaks by 4× upsampling. The short file has the first 11.5 seconds of v2, half a second of silence and the same passage in v3 from 12 seconds. The excerpt pair is matched separately. Specify `--seconds` to change the excerpt length. Use a fresh output directory. The comparison measures changes between software versions. A physical A/B test needs a recording of the same performance on a known unit.

## What actually plays

The table describes the bundled v3 sources. In automatic mode [local calibration](#automatic-local-setup) can supply measured voices, button recordings and percussion. Available [Omnidrums hits and timing](om84.md#drum-loop-comparison) take priority for supported drum lanes and panel patterns. For a fully synthesized render use [Omni Original](samples.md) with `--stock --bank builtin`. Using `--stock` alone keeps the bundled recordings available.

| Part | Default signal in v3 | How to change it |
|---|---|---|
| Strumplate | The pulse and tremolo layers use separate periodic waveforms, a common clock and a touch envelope | Adjust `sub`, `sustain` or `imperfection`. Use `om27` for the divider approximation |
| Chord buttons | One recorded button per attack, covering 12 roots × 7 qualities | `recordedChords:false` synthesizes the three tones separately. Sus4 and add9 always use the synthetic path unless you supply note samples |
| Bass | A blended pair of periodic waves with a changing harmonic balance | Program explicit bass events or use auto accompaniment |
| Classic drums | Five CC0 one-shots in kit `om84` on MIDI 36, 37, 38, 42 and 49. The ride substitutes for the crash assignment | The other nine sounds and all of `om108` use procedural synthesis |
| Other selectors | The steady keyboard tone uses a waveform table. The remaining digital timbres use the existing additive and FM models | Use isolated WAV files or a measured profile for a particular voice |

The recorded button is centered even in stereo. Three separate chord notes still go to MIDI. Changing A4 changes the playback rate. Transposition selects a different button by pitch class. A chord WAV note library or chord profile disables the entire bundled chord bank to keep the voicing consistent. Muting the separate bass lane leaves a little low root in recorded buttons. To remove it completely, use synthetic chords.

## Sources and processing

### Isolated chords

[beepcreep’s Omnichord pack](https://freesound.org/people/beepcreep/packs/10882/) identifies the instrument family. The model, output path and knob positions are unspecified. Each source page lists [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). These are the seven sources used for the button bank.

| Major | Minor | Seventh | Major seventh | Minor seventh | Augmented | Diminished |
|---|---|---|---|---|---|---|
| [173526](https://freesound.org/people/beepcreep/sounds/173526/) | [173531](https://freesound.org/people/beepcreep/sounds/173531/) | [173529](https://freesound.org/people/beepcreep/sounds/173529/) | [173532](https://freesound.org/people/beepcreep/sounds/173532/) | [173530](https://freesound.org/people/beepcreep/sounds/173530/) | [173528](https://freesound.org/people/beepcreep/sounds/173528/) | [173527](https://freesound.org/people/beepcreep/sounds/173527/) |

The input was the publicly available HQ MP3 preview of each set. The FLAC bank preserves the processed audio without a further lossy encode. It cannot restore detail removed by MP3. Each set runs through D♭, A♭, E♭, B♭, F, C, G, D, A, E, B and F♯.

1. Find 12 onsets per set from 10 ms RMS windows at 44.1 kHz. Inspect 4.2 seconds per onset. Verify the two expected upper tones and estimate the strongest low root with a Hann window and a quadratic fit to the log spectrum.
2. The measured low roots ran 13.67 to 21.13 cents sharp against A4 = 440 Hz, averaging 17.20 cents across 84 buttons. Apply one correction per button. This preserves small interval differences within a recording.
3. Blend a narrow notch at that root with the original signal to leave room for independent bass. Store four seconds per button at 24 kHz mono, 16-bit FLAC. The [index](../assets/bank/buttons.json) gives the source ID, source onset frame, original root frequency, original cents offset and destination frame. Keys use chromatic pitch class from C = 0 and a suffix.
4. Resample to the 48 kHz mix rate, extend long notes at a correlated crossfade and apply gate release. The original key-up sound is outside the four-second clip.

### Waveforms and percussion

The source is [Jan125’s Chordian at revision 018dac4](https://github.com/Jan125/pb.chordian/tree/018dac494ddf3cfecb677b8fc4d2e412c765bc52/_src/snd) under its [CC0 dedication](https://github.com/Jan125/pb.chordian/blob/018dac494ddf3cfecb677b8fc4d2e412c765bc52/license.md). These are emulator resources. Their provenance does not establish a direct recording of a specific Suzuki instrument.

The seven 100-point float32 cycles are `harp`, `harp_base`, `harp_mod`, `keyboard`, `chord`, `bass_base` and `bass_mod`. The five drum files use `drum_bd`, `drum_click`, `drum_snare`, `drum_hihat` and `drum_ride`. The first group retains its source bytes. The second was converted to 44.1 kHz 16-bit FLAC. All names omit the source prefix `chordian_`.

To rebuild the bundled resources from local inputs in a repository checkout, put the seven previews named by numeric ID with the `.mp3` extension and the twelve unprefixed `.raw` files in an input directory. Run `python tools/build_bank.py INPUT output/rebuilt` from the repository root. Normal rendering needs no network access. The source dedications apply to these resources only.

## Circuit evidence and software estimates

- The [OM-27 schematic](https://www.omnichord-heaven.com/service/OM-27_schematics.pdf) and [Erich Izdepski’s repair notes](https://erichizdepski.wordpress.com/2024/06/20/om-27-deep-dive/) describe clock division and switched tones. The earlier harp uses an odd-harmonic divider approximation. Absolute time sets the phase of the v3 oscillators, so an octave shares the underlying pitch motion. Slow drift and contact variation are deterministic. `imperfection:0` removes those two modeled variations. Sampled audio retains its own character.
- The [OM-84 schematic](https://www.omnichord-heaven.com/service/OM-84_schematics.pdf) shows four resistor groups of 33, 24, 18 and 10 kΩ. The code maps them across the 13 contact positions and compresses their gain ratios. The register mapping and exponent are estimates. A 22 kΩ and 15 nF path with a nominal 50 kΩ load gives a single-pole estimate around 695 Hz. Only part of this filtering is applied to the pre-shaped waves. The 47 mH and 0.22 µF values give an ideal LC frequency near 1.57 kHz. The small boost and damping are listening choices.
- The output uses soft saturation at 96 kHz before conversion back to 48 kHz. The speaker option uses an estimated 42 Hz coupling corner from 470 µF and 8 Ω, a 165 Hz to 5.9 kHz bandpass and broad peaks at 325 Hz and 2.35 kHz. These are engineering estimates. The cabinet response has not been measured. A supplied impulse replaces the estimated speaker filters. The line option skips the cabinet. Studio adds pan and a generated stereo room.
- [Suzuki’s selector table](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Appendix_En/Appendix_En-36.htm) and [product notes](https://www.suzuki-music.co.jp/special/omnichord_om-108/en/) guide the layer assignments. The software contains no factory PCM ROM, component-level circuit solver or verified transfer curve of a particular unit. The [instrument guide](omnichord.md) covers note frequencies, voice spectra, chord voicings and older models.

## Calibrate a particular instrument

Use the [recording workflow](panel.md#calibrate-from-your-own-recordings). Capture individual notes with fixed gain, no effects and one layer at a time. Reserve some notes for comparison. Compare attack time, decay, spectral balance, tremolo and pitch on these held-out notes after loudness matching. Use a second recording through the built-in speaker for the cabinet comparison. A dry note cannot serve as an impulse response.

```sh
python scripts/omni.py --score assets/last-train.json --calibrate notes --out output/measured --mp3
python scripts/omni.py --score assets/last-train.json --samples notes --out output/sampled --mp3
python scripts/omni.py --score assets/last-train.json --output speaker --ir cabinet.wav --out output/cabinet --mp3
```

The impulse input must be a non-silent mono WAV no longer than two seconds. Trim capture latency before use. Keep personal recordings outside the distributed skill. Only share recordings you have permission to redistribute.


## Model-specific OM-84 references

[Dehli Musikk’s Omni-84](https://benjamindehli.github.io/Omni-84/) identifies a Suzuki OM-84 System Two and lists 277 samples. The breakdown is 120 SonicStrings, 32 keyboard, 19 bass, 84 chord and 22 percussion sounds. The [publisher’s store](https://store.dehlimusikk.no/l/omni-84) offers several formats. The [source repository](https://github.com/benjamindehli/Omni-84#about-this-repository) excludes the recordings. Its code license does not establish redistribution rights for the audio. Check the terms of your own copy before using it for analysis or sharing a derived profile.

For isolated notes, choose the DecentSampler edition with accessible WAV files. The plugin’s packed sample file is outside the importer's scope. No audio or measured profile from that library ships with this project. The existing CC0 button collection remains unchanged.

| DecentSampler WAV prefix | Local profile | Reference |
|---|---|---|
| `SonicStrings2_` | `pulse` | [Standard voice](https://github.com/benjamindehli/Omni-84/blob/main/DecentSampler/SonicStrings.dspreset) |
| `SonicStrings1_` | `trem` | [Modulated voice](https://github.com/benjamindehli/Omni-84/blob/main/DecentSampler/SonicStrings.dspreset) |
| `Keyboard_` | `steady` | [Keyboard](https://github.com/benjamindehli/Omni-84/blob/main/DecentSampler/Keyboard.dspreset) |
| `Bass_` | `bass` | [Bass](https://github.com/benjamindehli/Omni-84/blob/main/DecentSampler/Bass.dspreset) |

### Automatic local setup

Leave the official `Omni-84-DecentSampler*.zip` in `~/Downloads`. The installer and the first v3 render look in `~/.omnichord-composer/inbox` first, then Downloads. Each location can also contain an extracted folder of the same name. The newest matching item in the first matching location wins. To select a specific file or replace an existing cache, run `python scripts/local_profile.py "path/to/library.zip"` from this skill folder. At the repository root the equivalent is `python setup.py --omni84 "path/to/library.zip"`.

The importer reads recognized single-note WAVs into temporary storage and validates 171 sounding pitches against the tested 2.2.0 layout. All four banks in that release sound one octave above their preset trigger numbers. The 559 ms bass recordings use a 500 ms minimum and a 450 ms spectral window. The other voices require 650 ms. An incomplete import cannot replace the working cache. A missing library leaves the stock engine available.

The cache is `~/.omnichord-composer/profiles/omni84-v2.json`. Set `OMNICHORD_HOME` to choose another private parent for `profiles` and `inbox`. It is shared by project and user skill copies. A valid cache takes precedence over new downloads. Use `--stock` to skip profile loading or `--profile` to specify a different JSON. Version 2 retains its original defaults. Manual `--samples` notes take priority wherever matched. The measured voices apply wherever the score uses pulse, trem, steady or bass, including compatible selectors on other model presets.

The new cache separates attack and body estimates. A previous v1 cache can still load when a fresh import is unavailable. Keeping the source in either discovery location also enables local chord and percussion playback. See the [harmonic comparison and limits](om84.md#local-sound-and-harmonic-checks). The pitch analyzer operates on isolated notes only.

### Manual measurement

Run the following from the skill directory using a Python environment with the requirements installed. Use only recordings you are authorized to analyze. Keep personal profiles in a private output directory.

```sh
python scripts/calibrate.py "path/to/Omni-84/Samples" --omni84 --out output/my-84.json
python scripts/omni.py --score assets/last-train.json --profile output/my-84.json --out output/local-84 --mp3
```

The importer searches subdirectories and reads individual notes such as `SonicStrings2_3A.wav`. A file’s nominal trigger becomes `triggerNote`. The analyzer checks that register and its two neighboring octaves for the strongest fundamental candidate. It measures the selected pitch and saves the sounding MIDI note separately. Check the reported ranges and compare a few isolated tones by ear. Strong overtones can mislead octave selection. The importer reports invalid WAVs and stops on duplicate pitch assignments. Chords and percussion are excluded from pitch analysis because a single fundamental cannot describe them. Without permission to analyze a library, use personal line recordings with the [standard workflow](panel.md#calibrate-from-your-own-recordings).

The filename mapping was tested on synthetic signals and the 171 individual notes of a local 2.2.0 installation. A match to an individual physical unit would require a separate recording of that unit. See the [50-loop audit](om84.md#drum-loop-comparison) for native meters, drum calibration and timing. The [Omnidrums pack by Jake Lipiec](https://jakelipiec.gumroad.com/l/omnidrums) offers 11 individual drum sounds recorded through a preamp and tape. It is a separate reference for percussion with audible recording-chain coloration.

## Calibrated output check

Run the following from the installed skill directory with a local profile. The comparison writes two full takes and `prior-then-clean.mp3`. The first passage uses the previous drive level. The second starts at 12 seconds with the reduced drive. Both use the same calibration, MIDI and loudness target.

```sh
python scripts/compare.py --score assets/blue-hour-ferry.json --drive-check --out output/drive
```

In a local test of the 26-second score, both full renders measured −20 LUFS. Compared with a least-squares linear fit to the oversampled amplifier input, the nonlinear residual fell from −28.5 to −39.6 dB relative to the fitted signal. The test used the entire mono recording immediately around the soft saturation stage. This measures added distortion on this performance only.

High-frequency energy above 8 kHz measured approximately −64.3 dBFS RMS for stock v3, −67.6 for the earlier calibration and −67.8 after the adjustment, using a sixth-order Butterworth high-pass on the output WAVs. That band contains musical harmonics and percussion. It cannot identify hiss by itself. There was no clipping. The calibrated oscillator synthesizes harmonics and envelopes, so broadband noise from the source WAVs is never directly replayed in this mode. Timbre, tremolo and overlapping decays can still sound grainy. Use `profileDriveDb:0` to recall the previous saturation level.
