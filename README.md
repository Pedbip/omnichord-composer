# Omnichord Composer 3.4.1

**An AI agent skill for composing original soundtracks inspired by the Suzuki Omnichord.** Describe a scene to Codex, Claude Code, or another agent that reads project instructions. The agent writes the notes, chords, and strumplate gestures into an editable JSON score. A local Python synthesizer renders it to WAV, MP3, and MIDI.

**Install** · [Codex marketplace](#codex-marketplace) · [Claude Code marketplace](#claude-code-marketplace) · [Skills CLI](#skills-cli) · [ZIP](#manual-zip) · [Git and Python](#git-and-python)

> Write 30 seconds of music for a reunion scene. Start with the harp alone, leave room for dialogue, and bring in the strings at 15 seconds. End with two widely spaced notes.

The synthesizer runs on your CPU and works offline after installation. It needs no API key. Your AI agent may have its own connection or subscription requirements.

**[Automatic OM-84 calibration](#automatic-om-84-calibration)** · [Compose with Stylophone and synths](#other-projects) · [Play the 21-second duet](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/signal-lights.mp3) · [Calibrate from local Omni-84 WAVs](skills/omnichord-composer/references/fidelity.md#model-specific-om-84-references)

## Get started with an AI agent

Choose **one** installation method per agent. This GitHub repository hosts the `pedbip-omnichord` marketplace. It provides one plugin, `omnichord-composer`, with one skill. Add this source directly in your client. No public directory listing or sample library download is required.

Run the commands below in a terminal unless a step says to use the chat. To render audio, use Python 3.10 or newer. The [Git and Python installer](#git-and-python) handles dependencies for you. For other methods, follow [First render](#first-render) after installation.

### Codex marketplace

Use a Codex CLI with `codex plugin` support. Run these from the project where you want to compose.

```sh
codex plugin marketplace add Pedbip/omnichord-composer
codex plugin add omnichord-composer@pedbip-omnichord
codex plugin list --marketplace pedbip-omnichord
```

Check for **installed, enabled** and start a new session. In the desktop app, restart after adding the source. If your client shows repository marketplaces, open the Plugins directory, select **Pedbip Omnichord** and choose **Omnichord Composer**. You can use that Install button in place of the second command. If your client lacks marketplace support, use the [Skills CLI](#skills-cli) or [ZIP](#manual-zip).

### Claude Code marketplace

In Claude Code chat, run these commands one at a time.

```text
/plugin marketplace add Pedbip/omnichord-composer
/plugin install omnichord-composer@pedbip-omnichord
/reload-plugins
```

Alternatively, use the terminal shortcut on Claude Code versions that support `--marketplace`.

```sh
claude plugin install omnichord-composer --marketplace Pedbip/omnichord-composer
claude plugin list
```

Check that the plugin is enabled. Open a new session or run `/reload-plugins`. To invoke the plugin skill explicitly, type `/omnichord-composer:omnichord-composer` followed by your request.

### Skills CLI

With Node.js and `npx` available, install just the skill in the current project. Pick the command for your agent.

```sh
npx skills add Pedbip/omnichord-composer --skill omnichord-composer -a codex
npx skills add Pedbip/omnichord-composer --skill omnichord-composer -a claude-code
```

Follow the prompts. Add `-g` for a personal installation across projects. Use `npx skills add Pedbip/omnichord-composer --list` to inspect the available skill first.

### Manual ZIP

Download the [standalone skill ZIP](https://github.com/Pedbip/omnichord-composer/releases/download/v3.4.1/omnichord-composer-v3.4.1.zip). Extract the `omnichord-composer` folder into one of these locations. Use your home folder for `~`.

| Agent | Current project | All projects |
|---|---|---|
| Codex | `.agents/skills/` | `~/.codex/skills/` or `$CODEX_HOME/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |

Check that `omnichord-composer/SKILL.md` is exactly one folder below the selected directory. Keep `scripts/`, `assets/` and `references/` alongside it. Start a new session.

### First render

After a marketplace, Skills CLI or ZIP install, open your music project and send this prompt to your agent.

> Use Omnichord Composer. Locate the installed skill folder containing SKILL.md. Create or reuse a Python 3.10+ virtual environment in this project, install the skill’s scripts/requirements.txt there, and run scripts/omni.py with the bundled assets/tide-clock.json score, --stock --bank builtin --mp3 and a fresh output prefix under this project’s output folder. Check the WAV, MIDI and MP3 durations.

Expect about **21.54 seconds** of music. The skill supplies the score and synthesis code. The agent can use the installed skill’s absolute paths while keeping the virtual environment and renders outside the plugin cache. If the skill appears twice, check for both a standalone copy and a plugin installation. If a Python module is missing, install the requirements using the same interpreter that renders the score.

### Git and Python

Use this option for the repository commands in the rest of the README. Install Git and Python 3.10 or newer. Use `py` on Windows or `python3` on macOS and Linux if your system uses those commands.

```sh
git clone https://github.com/Pedbip/omnichord-composer.git
cd omnichord-composer
python setup.py --agent both --test
```

The installer creates an isolated Python environment, installs dependencies, tests the engine, and registers the skill **in this project** for Codex and Claude Code. Listen to `output/test/panel.mp3`, then open the folder in your agent or start a new session there.

- For one client, replace `both` with `codex` or `claude`.
- To register the skill across your projects, run `python setup.py --agent both --user`. The installer upgrades recognized, unmodified earlier releases through v3.4.0 and leaves custom copies untouched.
- To use the synthesizer alone, run `python setup.py`. [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md), and [SKILL.md](skills/omnichord-composer/SKILL.md) provide instructions for agents working in this repository.

### Compose your first cue

Try this prompt.

> Use omnichord-composer to write a 20-second waltz in G minor with Omni 1 and the classic drum kit. Pause before the final sweep. Save the WAV, MP3, MIDI, and JSON score.

For a revision, try “Keep the melody, remove the drums from the first two bars, and let the last note ring longer.” The agent edits the score so you can change one passage and keep the rest of the composition.

### Updates

For Codex, refresh the source with `codex plugin marketplace upgrade pedbip-omnichord` and check the installed version with `codex plugin list --marketplace pedbip-omnichord`. For Claude Code, run `claude plugin marketplace update pedbip-omnichord` followed by `claude plugin update omnichord-composer@pedbip-omnichord`. Start a new session. For a Git checkout, run `git pull --ff-only` and repeat the original setup command.

See the [Codex marketplace guide](https://developers.openai.com/plugins/build/plugins), [Claude Code marketplace guide](https://code.claude.com/docs/en/discover-plugins) and [Skills CLI reference](https://github.com/vercel-labs/skills) for client-specific options.

## Generate an entire instrument

[Listen to Tide Clock with synthesized samples](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/tide-clock-synth.mp3) · [Download Omni Original, 552 MB](https://github.com/Pedbip/omnichord-composer/releases/download/v3.4.0/omni-original-v3.4.0.zip) · [Sample guide and recipe](skills/omnichord-composer/references/samples.md)

Ask your agent to make a single sound or a complete bank. The generator creates **1,596 samples** at 48 kHz and 24 bits, including 1,455 pitches across 24 layers, 108 voiced chords and 33 percussion sounds. The download adds 50 drum loops with matching MIDI files. The sounds are original approximations made with oscillators, envelopes and filtered noise. No commercial audio or private profiles are included.

```sh
python compose.py --score skills/omnichord-composer/assets/tide-clock.json --stock --bank builtin --out output/synth --mp3
python compose.py --make-bank pulse:A4 --out output/one-note
python compose.py --make-bank full --out output/Omni-Original
python compose.py --make-bank loops --out output/Omni-Original/loops
python compose.py --score skills/omnichord-composer/assets/tide-clock.json --stock --bank output/Omni-Original --out output/from-wav --mp3
```

The first command works without the large download. To design a different sound, copy [the recipe](skills/omnichord-composer/assets/original-bank.json), adjust a control such as attack or tremolo depth and pass `--recipe path/to/recipe.json` when generating samples. Use a new directory for each bank.

## Hear the tempo change

See [the agent instructions](skills/omnichord-composer/SKILL.md) for how to select a model, playing mode, chord layout and sound source. The [timing guide](skills/omnichord-composer/references/timing.md) shows how to calculate a scene length, place a change at an exact time and perform eight chord changes over four bars of 6/8.

**[Play Tide Clock](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/tide-clock.mp3)** · [MIDI](previews/tide-clock.mid) · [Editable score](skills/omnichord-composer/assets/tide-clock.json) · [OM-84 controls and measurements](skills/omnichord-composer/references/om84.md)

The first two bars sit at 80 BPM. At 6 seconds, Rock 1 accelerates to 120 BPM over two bars. Disco enters at about 10.87 seconds. Latin takes over, the tempo drops to 96 mid-bar, and the harp slows to 72 on the last chord. This public preview uses the stock bank. Run the following command for a locally calibrated performance.

```sh
python compose.py --score skills/omnichord-composer/assets/tide-clock.json --out output/tide-clock --mp3
```

## OM-84 drum recordings

All ten patterns were checked against 50 drum-only recordings from [Jake Lipiec’s Omnidrums](https://jakelipiec.gumroad.com/l/omnidrums). The update changes Disco, Latin, March and Tango, adds native 6/8 for Blues and Swing, and balances the five drum lanes. See [the measurements and limits](skills/omnichord-composer/references/om84.md#drum-loop-comparison).

The corrected grid works offline with the bundled bank. If you own the pack, keep `Omnidrums.zip` in Downloads or `~/.omnichord-composer/inbox`. The renderer picks individual hits from the local archive. The default `"rhythmTiming":"auto"` follows local tape timing when available and falls back to the grid. Use `"grid"` for steady MIDI synchronization or `"tape"` to require the archive. Cymbal attacks, releases and the way open hats close now follow the programmed style and tempo. The archive, extracted sounds and private timing data stay local.

## Automatic OM-84 calibration

The standard v3 engine uses local OM-84 measurements by default, including Stylophone duets. Once you have the [Dehli Musikk Omni-84 DecentSampler edition](https://benjamindehli.github.io/Omni-84/), calibration requires no file renaming, plugin installation or audio editing.

1. Get the **DecentSampler ZIP** from the [official store](https://store.dehlimusikk.no/l/omni-84). Leave `Omni-84-DecentSampler-2.2.0.zip` in your Downloads folder. The publisher handles access to the library.
2. Run `python setup.py --agent both --test` from the repository, or render normally with the standalone skill. Setup and the first v3 render look for the ZIP when no cached profile exists.
3. Look for `Installed 171 measured notes` during import and `Using local Omni-84 profile` when rendering. The 120 harp notes, 32 keyboard notes and 19 bass notes are analyzed locally. No Dehli Musikk samples or derived profile are distributed here.

Keep the archive in Downloads or `~/.omnichord-composer/inbox` for optional direct playback of the 84 chord buttons and 21 individual percussion hits. The new harmonic profile separates attack and body and corrects the line-output resonance. [See the 171-note check](skills/omnichord-composer/references/om84.md#local-sound-and-harmonic-checks).

For a different location or a fresh calibration use `python setup.py --omni84 "path/to/Omni-84-DecentSampler-2.2.0.zip"`. An extracted folder also works. Without the library the built-in engine remains available. Pass `--stock` to bypass the profile for one render.

```sh
python compose.py --score skills/omnichord-composer/assets/blue-hour-ferry.json --out output/ferry --mp3
```

[Blue Hour Ferry](skills/omnichord-composer/assets/blue-hour-ferry.json) begins with six seconds of exposed harp. The calibrated mix now enters the emulated amplifier 6 dB lower to reduce distortion during sweeps. The final loudness target stays the same. [Reproduce the listening test and review the measurements](skills/omnichord-composer/references/fidelity.md#calibrated-output-check).

## Hear the difference

[**Play v2 followed by v3**](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/last-train/v2-then-v3.mp3) · 23.5 seconds. The same passage starts again at **0:12**. Listen for the upper notes of the first sweep and the sustained chord that enters in the second bar.

The following previews use the stock v3.0 sound. **After the Last Train** is a 30-second original cue at 84 BPM. All three renders use identical MIDI and matched loudness. [Editable score](skills/omnichord-composer/assets/last-train.json) · [MIDI](previews/last-train/last-train.mid)

| Full recording | Sound |
|---|---|
| [v3 line out](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/last-train/v3-line.mp3) | Dry mono with the new harp, recorded chords and classic drums |
| [v3 speaker](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/last-train/v3-speaker.mp3) | The same performance through the estimated cabinet response |
| [v2 line out](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/last-train/v2-line.mp3) | The previous synthesizer at the same listening level |

The new engine includes **84 recorded chord buttons** covering seven qualities in all 12 keys. It synthesizes sus4 and add9 to complete the 108-button palette. The harp uses a shared clock, separate waveform tables for the two layers and a filter that changes as each note fades. The recordings identify the instrument family only. The OM-84 schematic guides parts of the signal path. See the [research, source credits, CC0 links and limits](skills/omnichord-composer/references/fidelity.md).

### Earlier listening examples

These five previews demonstrate v2. Add `--engine v2` to reproduce the earlier synthesis.

| MP3 preview | Length | What to listen for |
|---|---:|---|
| [Fireflies on the Porch](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/fireflies-on-the-porch.mp3) | 45 s | An original cue in D minor. [Score](skills/omnichord-composer/assets/fireflies-on-the-porch.json) · [MIDI](previews/fireflies-on-the-porch.mid) |
| [Ten OM-108 voices](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/ten-voices.mp3) | 31 s | The same gesture changes tone every three seconds |
| [Two drum kits](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/drum-kits.mp3) | 11 s | The classic kit repeats the same 14 hits at five seconds |
| [Panel controls](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/panel.mp3) | 12 s | Synchronized accompaniment, a chord change, an abrupt stop, and a keyboard solo |
| [Vintage voices](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/vintage-voices.mp3) | 31 s | Harp, pulse, strings, marimba, steel drum, flute, brass, jazz organ, chimes, and synth |

[Download the listening guide](https://github.com/Pedbip/omnichord-composer/raw/refs/heads/main/docs/listening-guide.html) and open it in a browser. It includes all five recordings and an interactive strumplate. Change the chord, tuning, or transposition to explore the notes and frequencies without installing Python.

## What is an Omnichord?

Suzuki introduced the Omnichord in 1981. It combines chord buttons, a touch-sensitive strip called a *strumplate*, and bass and drum accompaniment. Choose a chord with one hand and slide a finger across the plate with the other. A quick sweep puts the notes close together. A single tap lets one note stand out. [Suzuki’s instrument history](https://www.suzuki-music.co.jp/special/omnichord_om-108/en/)

This project takes the **OM-108** as its main reference. Omni 1 pairs a mellow pulse with tremolo. Omni 2 pairs that same pulse with synth strings. Compare the first six seconds of the [voice demo](previews/ten-voices.mp3) to hear how the second layer changes the character of the sound. [Suzuki’s voice assignments](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Appendix_En/Appendix_En-36.htm)

![The C major strumplate starts on C4, E4, G3 and ends four octaves above the root.](docs/strumplate.svg)

In C major, a sweep begins **C4, E4, G3**. That downward jump to G3 comes from the instrument’s pitch layout. Notes fall into groups spanning F♯ through F, with pitches crossing the boundary folded down an octave. The pattern repeats up to C8. [Suzuki’s strumplate diagram](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Appendix_En/Appendix_En-35.htm)

## How the 108 chords work

The panel combines **12 roots with nine chord types**. Each chord places three notes on the strumplate. Here are the software voicings for C. The same intervals apply to every other root.

| Symbol | Chord type | Strumplate notes | Musical character |
|---|---|---|---|
| `C` | Major | C · E · G | Rest |
| `Cm` | Minor | C · E♭ · G | Reflection |
| `C7` | Dominant seventh | C · E · B♭ | Tension pulling toward resolution |
| `Cmaj7` | Major seventh | C · E · B | Warmth with a little friction |
| `Cm7` | Minor seventh | C · E♭ · B♭ | Gentle melancholy |
| `Caug` | Augmented | C · E · G♯ | Instability |
| `Cdim` | OM-108 diminished | C · E♭ · A | A tense passing chord |
| `Csus4` | Suspended fourth | C · F · G | Delayed resolution |
| `Cadd9` | Added ninth | C · D · G | An open sound without the third |

The OM-108 omits the fifth in seventh chords and treats diminished chords as diminished sevenths without the fifth. That explains the A in `Cdim`. [Chord manual](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Play_En/Play_En-9.htm) · [Suzuki’s explanation of diminished chords](https://www.suzuki-music.co.jp/support/faq/?child_category=&keyword=&parent_category=&question_id=55236)

For `add9`, the default omits the third based on [an independent tuner check](https://www.reddit.com/r/Omnichord/comments/1ent5wx/the_om108_only_has_96_chords/). The contact order is an estimate. Set `add9` to `no3`, `fifthFirst`, or `no5` to compare the three available layouts.

[All 1,404 chord positions](skills/omnichord-composer/references/strumplate.csv) · [MIDI frequencies for A4 from 434 to 446 Hz](skills/omnichord-composer/references/frequencies.csv)

## Render from the terminal

After setup, recreate the new cue or change the output from line to speaker.

```sh
python compose.py --score skills/omnichord-composer/assets/last-train.json --out output/train --mp3
python compose.py --score skills/omnichord-composer/assets/last-train.json --output speaker --out output/speaker --mp3
```

Use `--engine v2` for the previous engine. To generate all three level-matched takes and the short A/B file together, follow the [comparison instructions](skills/omnichord-composer/references/fidelity.md#choose-a-reference).

To render the earlier studio examples with the new engine, use these commands.

```sh
python compose.py --score skills/omnichord-composer/assets/fireflies-on-the-porch.json --out output/fireflies --mp3
python compose.py --demo --out output/voices --mp3
```

The first command recreates the 45-second cue. The second compares all ten voices. Both produce 48 kHz, 24-bit stereo WAV, type 1 MIDI, and MP3. For dry mono output, set `"output": "line"` in the score. MIDI stores performance events, so playback depends on your receiving instrument.

### Write your first eight seconds

Save this as `scene.json` and run `python compose.py --score scene.json --out output/scene --mp3`.

```json
{
  "bpm": 80,
  "meter": 4,
  "tail": 2,
  "voice": "omni1",
  "sub": 0.32,
  "bars": [
    {"chord": "Gm7", "sweeps": [[0, 0, 5, 0.5, 0.75], [2, 5, 3, 0.6, 0.5]]},
    {"chord": "C", "sweeps": [[0, 0, 6, 1.1, 0.7]], "bass": []}
  ]
}
```

Each entry in `sweeps` describes a finger movement. In `[0, 0, 5, 0.5, 0.75]`, the sweep starts on beat zero, crosses contacts 0 through 5 in half a beat, and uses an intensity of 0.75. The two bars take six seconds. The tail adds two seconds for the sound to fade.

## Tempo and OM-84 controls

Use `"model":"om84", "mode":"auto"` with `rock1`, `rock2`, `disco`, `latin`, `country`, `march`, `tango`, `blues`, `swing` or `waltz`. Use `"meter":3` for Waltz and `"meter":"6/8"` for Blues and Swing. These ten reconstructions include chord gates, walking bass and five percussion lanes. Their [CC0 Chordian patterns](https://github.com/Jan125/pb.chordian/tree/018dac494ddf3cfecb677b8fc4d2e412c765bc52/_patterns/default) have no verified match to Suzuki ROM data. Select `"rhythmBank":"studio"` for the earlier grooves.

Set `bpm` at the beginning or in any bar. Set `endBpm` for a ramp. Use `"tempoMap":[[2,1.5,105]]` for a change inside the third bar. The renderer, MIDI clock, files, synth followers and Stylophone stems use the same timeline.

The [OM-84 guide](skills/omnichord-composer/references/om84.md) covers all 84 button combinations, 51 memory slots, rests, Repeat, Skip, keyboard layering and MIDI pedal recording. The [original manual](https://www.omnichord-heaven.com/downloads/manuals/om-84/OM-84_Operation_Manual.html) documents the instrument controls. The pitch layout remains based on the OM-108 and pedal recording runs before offline rendering.

## What the emulation covers

The skill includes the ten OM-108 voice pairs, vintage sounds, 19 studio styles plus ten OM-84 patterns, two 14-sound drum kits, four MIDI transmission presets, and a studio mode for editing. Score events control manual, automatic, and keyboard modes.

The repository includes the agent instructions and musical defaults. **Matching a physical unit requires recordings of that instrument.** Measure your own notes with `--calibrate notes`, apply a saved profile with `--profile`, play isolated WAV notes with `--samples` or use a measured cabinet response with `--output speaker --ir cabinet.wav`. See the [panel guide](skills/omnichord-composer/references/panel.md) for calibration and optional MIDI output.

## Other projects

### [Stylophone Composer](https://github.com/Pedbip/stylophone-composer)

Write one piece across both projects. The Omnichord can play alongside a Stylophone melody, drive the companion synths directly, or do both. A pad can hold the selected chord, an arpeggiator can pick out its notes, a pluck can double the strumplate, and a synth bass can follow the root or played bass line. Change the harmony once and the linked synth tracks update on the next render.

[**Listen to Signal Lights**](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/signal-lights.mp3) · [Joint score](skills/omnichord-composer/assets/signal-lights.json) · [Combined MIDI](previews/signal-lights.mid) · [Stylophone tabs](previews/signal-lights.stylophone.tabs.txt) · [Standalone partner score](previews/signal-lights.stylophone.json)

> Write a 20-second cue for Omnichord, Stylophone and synths. Let the harp open each phrase. Answer it with a short stylus slide, have the pad follow the chord buttons and double the root on the sub synth.

After Omnichord setup, clone the companion into a sibling folder if needed and run the example from the Omnichord repository.

```sh
git clone https://github.com/Pedbip/stylophone-composer.git ../stylophone-composer
python compose.py --score skills/omnichord-composer/assets/signal-lights.json --stylophone-dir ../stylophone-composer --out output/lights --mp3
```

If both skills are installed together, omit `--stylophone-dir`. The command exports a stereo mix, synchronized instrument stems, combined and separate MIDI, numbered tabs for the stylus, and an editable partner score. For two existing scores use `--stylophone-score`. To send the other agent an expanded JSON without installing the second engine, use `--export-stylophone`. See the [duet guide](skills/omnichord-composer/references/duets.md) for examples and routing.

## Further reading

- [Writing and editing scores](skills/omnichord-composer/references/score.md)
- [Modes, kits, vintage profiles, MIDI, and calibration](skills/omnichord-composer/references/panel.md)
- [Instrument research and measurements of the synthesis](skills/omnichord-composer/references/omnichord.md)
- [Reproducible tests](skills/omnichord-composer/scripts/verify.py) with `python setup.py --test`

An independent project inspired by Suzuki instruments.
