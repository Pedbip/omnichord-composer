# Omnichord Composer 4.2.0

**An AI agent skill for composing original soundtracks inspired by the Suzuki Omnichord.** Describe a scene to Codex, Claude Code, or another agent that reads project instructions. The agent writes the notes, chords, and strumplate gestures into an editable JSON score. A local Python synthesizer renders it to WAV, MP3, and MIDI.

**Install** · [Codex marketplace](#codex-marketplace) · [Claude Code marketplace](#claude-code-marketplace) · [Skills CLI](#skills-cli) · [ZIP](#manual-zip) · [Git and Python](#git-and-python)

> Write 30 seconds of music for a reunion scene. Start with the harp alone, leave room for dialogue, and bring in the strings at 15 seconds. End with two widely spaced notes.

The synthesizer runs on your CPU and works offline after installation. It needs no API key. Your AI agent may have its own connection or subscription requirements.

[Hear all nine Composer skills](#compose-with-all-nine-skills) · [Chord buttons](#how-the-108-chords-work) · [Playing controls](#playing-controls) · **[Compare one song on all nine models](#one-song-on-nine-omnichords)** · [45-second preview](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/quick-listen.mp3) · [Panel settings](#panel-settings) · [Model guide](#nine-models) · [Compose with Stylophone and synths](#other-projects) · [OM-84 measurements](skills/omnichord-composer/references/fidelity.md)

Version 4 synthesizes the harp, chords, bass, keyboard and drums in Python. It works offline after dependency installation. Everyone gets the same instrument without downloading a sound library.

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

Download the [standalone skill ZIP](https://github.com/Pedbip/omnichord-composer/releases/download/v4.2.0/omnichord-composer-v4.2.0.zip). Extract the `omnichord-composer` folder into one of these locations. Use your home folder for `~`.

| Agent | Current project | All projects |
|---|---|---|
| Codex | `.agents/skills/` | `~/.codex/skills/` or `$CODEX_HOME/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |

Check that `omnichord-composer/SKILL.md` is exactly one folder below the selected directory. Keep `scripts/`, `assets/` and `references/` alongside it. Start a new session.

### First render

After a marketplace, Skills CLI or ZIP install, open your music project and send this prompt to your agent.

> Use Omnichord Composer. Locate the installed skill folder containing SKILL.md. Create or reuse a Python 3.10+ virtual environment in this project, install the skill’s scripts/requirements.txt there, and run scripts/omni.py with the bundled assets/tide-clock.json score, --mp3 and a fresh output prefix under this project’s output folder. Check the WAV, MIDI and MP3 durations.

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
- To register the skill across your projects, run `python setup.py --agent both --user`. The installer upgrades recognized, unmodified earlier releases through v4.1.0 and leaves custom copies untouched.
- To use the synthesizer alone, run `python setup.py`. [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md), and [SKILL.md](skills/omnichord-composer/SKILL.md) provide instructions for agents working in this repository.

### Compose your first cue

Try this prompt.

> Use omnichord-composer to write a 20-second waltz in G minor with Omni 1 and the classic drum kit. Pause before the final sweep. Save the WAV, MP3, MIDI, and JSON score.

For a revision, try “Keep the melody, remove the drums from the first two bars, and let the last note ring longer.” The agent edits the score so you can change one passage and keep the rest of the composition.

### Updates

For Codex, refresh the source with `codex plugin marketplace upgrade pedbip-omnichord` and check the installed version with `codex plugin list --marketplace pedbip-omnichord`. For Claude Code, run `claude plugin marketplace update pedbip-omnichord` followed by `claude plugin update omnichord-composer@pedbip-omnichord`. Start a new session. For a Git checkout, run `git pull --ff-only` and repeat the original setup command.

See the [Codex marketplace guide](https://developers.openai.com/plugins/build/plugins), [Claude Code marketplace guide](https://code.claude.com/docs/en/discover-plugins) and [Skills CLI reference](https://github.com/vercel-labs/skills) for client-specific options.

## Compose with all nine skills

**Night Crossing** is an original eight-bar piece in D minor at 100 BPM. Listen for the synth pluck echoing the handpan, then follow the low synth as the Omnichord chords change.

[Listen to the mix · 22 seconds](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/night-crossing.mp3) · [Edit the score](skills/omnichord-composer/assets/night-crossing.json) · [Download MIDI](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/night-crossing.mid) · [Read the arrangement guide](skills/omnichord-composer/references/ensemble.md)

> Write a short cue for handpan, theremin and an OM-84. Let the handpan lead, answer with the theremin and have a Stylophone synth double the handpan. Give me the mix, MIDI and separate tracks.

Omnichord Composer coordinates the session. Each skill plays its own score with its own engine. Use any subset. For a session without an audible harp, set `includeOmnichord` to `false` and keep the guide bars for timing.

| Composer | What you can write | Role in Night Crossing |
|---|---|---|
| [Omnichord](https://github.com/Pedbip/omnichord-composer) | Chord buttons, harp sweeps, keys and automatic accompaniment | OM-84 chord changes and strums |
| [Handpan](https://github.com/Pedbip/handpan-composer) | Tuned fields, strike techniques and ringing metal | Pitched attacks that also trigger the synth |
| [LIVEN Ambient](https://github.com/Pedbip/liven-ambient-composer) | Moving layers, steps and parameter locks | A sustained pad |
| [Kaossilator](https://github.com/Pedbip/kaossilator-composer) | KO-1 programs, scales, XY touches and gates | Short L.00 gestures |
| [Chiptune](https://github.com/Pedbip/chiptune-composer) | Chip and FM patches, patterned figures and bends | High glass accents |
| [Handmusic](https://github.com/Pedbip/handmusic-composer) | Claps, fingers, footsteps and tabletop percussion | The rhythmic pulse |
| [Seaboard](https://github.com/Pedbip/seaboard-composer) | Per-note pressure, bends, slides and releases | A soft RISE 2 line |
| [Theremin](https://github.com/Pedbip/theremin-composer) | Continuous pitch, volume envelopes and vibrato | A floating response |
| [Stylophone](https://github.com/Pedbip/stylophone-composer) | Stylus melodies and independent or triggered synth voices | Lead, bass and the handpan echo |

Install just the skills you want from their marketplace instructions and use their dependencies in the Omnichord Python environment. Chiptune also needs Node.js 18 or later. To reproduce the complete demo, install all eight companions. In the repository, run the following commands after setup.

```sh
python compose.py --companions
python compose.py --score skills/omnichord-composer/assets/night-crossing.json --out output/night --mp3
python skills/omnichord-composer/scripts/check_ensemble.py output/night
```

Run the checker with the project environment active. If a companion is missing from discovery, add a trusted path such as `--composer-dir kaossilator=../kaossilator-composer` to the render command. The checker tests the supplied example, including a separate pass through seven synth voices.

**Connect any part to a synth.** A Stylophone track with `"voice":"pluck","followPart":"handpan"` plays the handpan's MIDI attacks and velocities. For drums, add `"triggerNote":38` to play a single bass note. Adjust `triggerGate` in beats. The source keeps its own expressive curves. For Omnichord use `follow` with `root`, `chords`, `plate` or `bass`. Use written bars for independent synth melodies.

**Keep the parts in time.** Omnichord, Stylophone, Theremin and a Handpan part starting at beat zero can share tempo ramps. For other parts, use separate entries on steady stretches or opt into `freeTime` for independent timing. Export a mix, aligned 48 kHz WAV stems, editable JSON, individual MIDI files and a multitrack MIDI file. Assign each part to its own instrument in your DAW. The MIDI file carries performance events and the WAV files preserve the sounds.

## One song on nine Omnichords

[**Hear all nine in 45 seconds**](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/quick-listen.mp3) · [**Play the full OM-84 mix**](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om84.mp3)

*Luzes de Bolso* (Pocket Lights) is an original 24-bar piece in A minor at 108 BPM. In the quick comparison, each instrument plays the same 15 strumplate notes over C and G from bars 7–8. A new model starts every five seconds. The clips use dry mono output and matched loudness. Listen for the attack of the first sweep and the way the last notes fade.

Each row below links to two complete 55-second recordings. **Full mix** keeps the same Stylophone melody and synth sequence throughout the comparison. **Omnichord only** lets you hear the harp, chords, bass and rhythm without the other instruments. The break at 0:27 is a good place to compare the harps.

| Quick clip | Model | Voice | Listen | Edit |
|---|---|---|---|---|
| 0:00 | OM-27 | Divider harp | [Full mix](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om27.mp3) · [Omnichord only](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om27-solo.mp3) | [Score](previews/pocket-lights/om27.json) · [MIDI](previews/pocket-lights/om27.mid) |
| 0:05 | OM-36 | Single harp | [Full mix](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om36.mp3) · [Omnichord only](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om36-solo.mp3) | [Score](previews/pocket-lights/om36.json) · [MIDI](previews/pocket-lights/om36.mid) |
| 0:10 | OM-84 | Dual harp | [Full mix](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om84.mp3) · [Omnichord only](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om84-solo.mp3) | [Score](previews/pocket-lights/om84.json) · [MIDI](previews/pocket-lights/om84.mid) |
| 0:15 | OM-100 | Guitar | [Full mix](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om100.mp3) · [Omnichord only](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om100-solo.mp3) | [Score](previews/pocket-lights/om100.json) · [MIDI](previews/pocket-lights/om100.mid) |
| 0:20 | OM-200M | Jazz organ | [Full mix](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om200m.mp3) · [Omnichord only](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om200m-solo.mp3) | [Score](previews/pocket-lights/om200m.json) · [MIDI](previews/pocket-lights/om200m.mid) |
| 0:25 | OM-150 | Marimba | [Full mix](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om150.mp3) · [Omnichord only](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om150-solo.mp3) | [Score](previews/pocket-lights/om150.json) · [MIDI](previews/pocket-lights/om150.mid) |
| 0:30 | OM-250M | Harp | [Full mix](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om250m.mp3) · [Omnichord only](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om250m-solo.mp3) | [Score](previews/pocket-lights/om250m.json) · [MIDI](previews/pocket-lights/om250m.mid) |
| 0:35 | OM-300 | Omnichord | [Full mix](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om300.mp3) · [Omnichord only](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om300-solo.mp3) | [Score](previews/pocket-lights/om300.json) · [MIDI](previews/pocket-lights/om300.mid) |
| 0:40 | OM-108 | Omni 1 | [Full mix](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om108.mp3) · [Omnichord only](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/pocket-lights/om108-solo.mp3) | [Score](previews/pocket-lights/om108.json) · [MIDI](previews/pocket-lights/om108.mid) |

All nine scores use `panelOnly: true`. The OM-27 plays Am, F, C and Dm in place of Am7, Fmaj7, Cmaj7 and Dm7. The other eight keep the original harmony. Each model uses its own Rock rhythm when the drums enter. The voice choices highlight different presets within shared sound families, including the OM-100 and OM-200M. These are software reconstructions. See [what was measured](skills/omnichord-composer/references/fidelity.md).

To render a full mix, install [Stylophone Composer](#other-projects) alongside this project. Replace `om84` with any model filename in the table. To render only the Omnichord, copy the JSON and remove the top-level `stylophone` and `duetMix` fields.

```sh
python compose.py --score previews/pocket-lights/om84.json --stylophone-dir ../stylophone-composer --out output/pocket-lights-84 --mp3
```

## Nine models

[**Play Nine Panels**](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/nine-panels.mp3) · [Score](skills/omnichord-composer/assets/nine-panels.json) · [MIDI](previews/nine-panels.mid)

Listen for the same gesture on G every four seconds. The second bar adds a rhythm. The selection changes between instruments so you can audition different parts of their palettes.

| Start | Model | Chords | What to try |
|---|---|---:|---|
| 0:00 | OM-27 | 27 | Divider harp and combined rhythms |
| 0:04 | OM-36 | 84 | Single harp, System One |
| 0:08 | OM-84 | 84 | Two layers, 51 memory slots and ten reconstructed patterns |
| 0:12 | OM-100 | 84 | First digital voice set |
| 0:16 | OM-200M | 84 | Same family with keyboard, 80 memory slots and MIDI |
| 0:20 | OM-150 | 84 | Revised sounds and the sustained Omnichord chord |
| 0:24 | OM-250M | 84 | Independent melody sounds, 120 slots, intro and ending |
| 0:28 | OM-300 | 84 | Brighter digital sound and rhythm variations |
| 0:32 | OM-108 | 108 | Ten voice pairs, playable drums and extended chords |

The default model is OM-108. See [the model guide](skills/omnichord-composer/references/models.md) for manuals, circuits, restrictions and shared sound families. Each sound is a reconstruction. The OM-84 has the strongest recording evidence.

```sh
python compose.py --models
python compose.py --score skills/omnichord-composer/assets/nine-panels.json --out output/nine --mp3
```

## Panel settings

Starting with v4.1, **`panelOnly` defaults to `true`**. Choose a model and the engine checks its supported chords, voices, rhythms, keyboard, memory and transposition. Studio mode still allows overdubs. Panel checks are independent of audio quality.

> Write a 20-second piece for the OM-27 using only the controls on its panel.

For more creative freedom, ask the agent to combine models or set `"panelOnly": false` in the score. A bar can override the score setting for just that passage. The following example combines the OM-27 harp with an FM melody, extended chords and a funk rhythm.

```json
{
  "model": "om27", "panelOnly": false, "mode": "studio",
  "bpm": 120, "key": "fm", "rhythm": "funk",
  "bars": [
    {"chord": "Am7", "melody": [[1, "E5", 0.5, 0.7]]},
    {"chord": "Dadd9", "melody": [[1, "A4", 1, 0.7]]}
  ]
}
```

**Older scores** that mixed panel features without specifying `panelOnly` may now fail a check. Use `--creative` to play them as before or save `"panelOnly": false` in the JSON. Use `--panel-only` to check every bar against its model. Both CLI flags override the score and all bar settings for one run. The input file stays unchanged.

```sh
python compose.py --score scene.json --creative --out output/free --mp3
python compose.py --score scene.json --panel-only --out output/panel --mp3
```

## Export your own sounds

Generate one note, a chord button, an entire instrument or a loop set for your DAW. The full export contains 1,926 WAVs across 29 pitched layers, 108 voiced buttons and 33 drum hits. The loop export adds 50 two-bar WAVs and matching MIDI files. See [recipes and ranges](skills/omnichord-composer/references/samples.md).

```sh
python compose.py --make-bank pulse:A4 --out output/one-note
python compose.py --make-bank full --out output/Omni-Original
python compose.py --make-bank loops --out output/Omni-Original/loops
```

## Hear the tempo change

See [the agent instructions](skills/omnichord-composer/SKILL.md) for how to select a model, playing mode, chord layout and sound source. The [timing guide](skills/omnichord-composer/references/timing.md) shows how to calculate a scene length, place a change at an exact time and perform eight chord changes over four bars of 6/8.

**[Play Tide Clock](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/tide-clock.mp3)** · [MIDI](previews/tide-clock.mid) · [Editable score](skills/omnichord-composer/assets/tide-clock.json) · [OM-84 controls and measurements](skills/omnichord-composer/references/om84.md)

The first two bars sit at 80 BPM. At 6 seconds, Rock 1 accelerates to 120 BPM over two bars. Disco enters at about 10.87 seconds. Latin takes over, the tempo drops to 96 mid-bar, and the harp slows to 72 on the last chord. The preview uses the native OM-84 sound and timing.

```sh
python compose.py --score skills/omnichord-composer/assets/tide-clock.json --out output/tide --mp3
```

## Upgrading from v3

Remove external sample and profile paths from old scores and commands. The renderer no longer scans Downloads or imports banks. Use `"rhythmTiming":"grid"` for exact drum placement. See [how the native sound was checked](skills/omnichord-composer/references/fidelity.md).

## Historical listening tests

[**Play v2 followed by v3**](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/last-train/v2-then-v3.mp3) · 23.5 seconds. The same passage starts again at **0:12**. Listen for the upper notes of the first sweep and the sustained chord that enters in the second bar.

The following previews use the stock v3.0 sound. **After the Last Train** is a 30-second original cue at 84 BPM. All three renders use identical MIDI and matched loudness. [Editable score](skills/omnichord-composer/assets/last-train.json) · [MIDI](previews/last-train/last-train.mid)

| Full recording | Sound |
|---|---|
| [v3 line out](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/last-train/v3-line.mp3) | Dry mono with the new harp, recorded chords and classic drums |
| [v3 speaker](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/last-train/v3-speaker.mp3) | The same performance through the estimated cabinet response |
| [v2 line out](https://raw.githubusercontent.com/Pedbip/omnichord-composer/main/previews/last-train/v2-line.mp3) | The previous synthesizer at the same listening level |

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

The OM-108 panel combines **12 roots with nine chord types**. Each chord places three notes on the strumplate. Press the listed buttons together. In these examples, F is the column immediately to the left of C. The notes show the software voicings for C. The same intervals apply to every other root.

| Symbol | OM-108 buttons | Chord type | Strumplate notes | Musical character |
|---|---|---|---|---|
| `C` | C major | Major | C · E · G | Rest |
| `Cm` | C minor | Minor | C · E♭ · G | Reflection |
| `C7` | C seventh | Dominant seventh | C · E · B♭ | Tension pulling toward resolution |
| `Cmaj7` | C major + C seventh | Major seventh | C · E · B | Warmth with a little friction |
| `Cm7` | C minor + C seventh | Minor seventh | C · E♭ · B♭ | Gentle melancholy |
| `Caug` | All three C buttons | Augmented | C · E · G♯ | Instability |
| `Cdim` | C major + C minor | OM-108 diminished | C · E♭ · A | A tense passing chord |
| `Csus4` | C major + F seventh | Suspended fourth | C · F · G | Delayed resolution |
| `Cadd9` | C major + F minor | Added ninth | C · D · G | An open sound without the third |

The OM-108 omits the fifth in seventh chords and treats diminished chords as diminished sevenths without the fifth. That explains the A in `Cdim`. [Chord manual](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Play_En/Play_En-9.htm) · [Suzuki’s explanation of diminished chords](https://www.suzuki-music.co.jp/support/faq/?child_category=&keyword=&parent_category=&question_id=55236)

For `add9`, the default omits the third based on [an independent tuner check](https://www.reddit.com/r/Omnichord/comments/1ent5wx/the_om108_only_has_96_chords/). The contact order is an estimate. Set `add9` to `no3`, `fifthFirst`, or `no5` to compare the three available layouts.

[All 108 button combinations, intervals and supported models](skills/omnichord-composer/references/chords.csv) · [All 1,404 chord positions](skills/omnichord-composer/references/strumplate.csv) · [MIDI frequencies for A4 from 434 to 446 Hz](skills/omnichord-composer/references/frequencies.csv)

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

## Playing controls

Start with `python compose.py --models` to see the valid controls for your panel. The following recipes use [score fields](skills/omnichord-composer/references/score.md). Each row points to the complete settings and examples.

| What you want to play | How it works |
|---|---|
| [A chord by hand](skills/omnichord-composer/references/panel.md) | In `manual` mode set `chord` and a local `press` beat. With `hold` on, leave the next chord out to continue or write `"-"` to release. With hold off, use `chordLength`. |
| [A strum or a single tap](skills/omnichord-composer/references/omnichord.md) | Each entry in `sweeps` sets the beat, start contact, end contact, spread in beats, strength and optional gate. Try `[0,0,12,0.8,0.7]`. Reverse the contacts to sweep back or use the same number twice for one note. |
| [Voice layers and pitch](skills/omnichord-composer/references/models.md) | Choose `voice` and balance `main` and `sub`. Adjust `sustain` for the decay and `vibrato` in cents. Tune `a4` from 434 to 446 Hz. Where available, `transpose` shifts chords, plate and bass. Edit keyboard pitches separately. |
| [Keyboard and overdubs](skills/omnichord-composer/references/score.md) | In `keyboard` mode choose `key` for the melody, `keySub` for its second layer and `octave` for range. Use `studio` to overdub harp and keys. On OM-84 use memory to play melody over stored changes. |
| [Accompaniment](skills/omnichord-composer/references/models.md) | In `auto` mode choose `rhythm` and `rhythmBank`. Use `sync` to wait for the chord. Lower `bassLevel`, write a `bass` line or use `"bass":[]` for silence. `chordPlus` adds offbeat replies on OM-150, OM-250M and OM-300. |
| [Drums and breaks](skills/omnichord-composer/references/panel.md) | `kit` selects the sounds. Write `hits` for individual strikes and `fill` for a last-beat variation. On OM-250M and OM-300 use `section` for an intro or ending. `instantOff` stops a synchronized performance and plays a clap in OM-108 keyboard mode. |
| [Memory and pedals](skills/omnichord-composer/references/om84.md) | Store changes in `memory`. Advance by bar or schedule `pedal` cues within a bar. OM-84 has 51 slots, OM-200M has 80 and OM-250M and OM-300 have 120. |
| [Timing](skills/omnichord-composer/references/timing.md) | Count quarter notes from zero. Choose `meter`, then steps with `bpm` or `tempoMap` and ramps with `endBpm`. Allow `tail` for release. `seconds` fixes the file endpoint and can cut notes. |
| [Output and MIDI](skills/omnichord-composer/references/panel.md) | `line` is dry mono, `speaker` models the cabinet and `studio` adds stereo room sound. For a single instrument preview MIDI transmission with `--dry-midi` before selecting an output. |
| [Design and export sounds](skills/omnichord-composer/references/samples.md) | A `recipe` changes the native synthesis. Use `--make-bank` for reusable WAVs. Rendering needs no imported sample library. |

## Tempo and OM-84 controls

Use `"model":"om84", "mode":"auto"` with `rock1`, `rock2`, `disco`, `latin`, `country`, `march`, `tango`, `blues`, `swing` or `waltz`. Use `"meter":3` for Waltz and `"meter":"6/8"` for Blues and Swing. These ten reconstructions include chord gates, walking bass and five percussion lanes. Their [CC0 Chordian patterns](https://github.com/Jan125/pb.chordian/tree/018dac494ddf3cfecb677b8fc4d2e412c765bc52/_patterns/default) have no verified match to Suzuki ROM data. Select `"rhythmBank":"studio"` for the earlier grooves.

Set `bpm` at the beginning or in any bar. Set `endBpm` for a ramp. Use `"tempoMap":[[2,1.5,105]]` for a change inside the third bar. The renderer, MIDI clock, files, synth followers and Stylophone stems use the same timeline.

The [OM-84 guide](skills/omnichord-composer/references/om84.md) covers all 84 button combinations, 51 memory slots, rests, Repeat, Skip, keyboard layering and MIDI pedal recording. The [original manual](https://www.omnichord-heaven.com/downloads/manuals/om-84/OM-84_Operation_Manual.html) documents the instrument controls. The pitch layout remains based on the OM-108 and pedal recording runs before offline rendering.

## What the emulation covers

The skill includes the ten OM-108 voice pairs, vintage sounds, 19 studio styles plus ten OM-84 patterns, two 14-sound drum kits, four MIDI transmission presets, and a studio mode for editing. Score events control manual, automatic, and keyboard modes.

The [signal path and measurements](skills/omnichord-composer/references/fidelity.md) describe the instrument models, the offline OM-84 comparisons and the remaining differences. For MIDI routing see the [panel guide](skills/omnichord-composer/references/panel.md).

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
- [Modes, kits, vintage profiles and MIDI](skills/omnichord-composer/references/panel.md)
- [Instrument research and measurements of the synthesis](skills/omnichord-composer/references/omnichord.md)
- [Reproducible tests](skills/omnichord-composer/scripts/verify.py) with `python setup.py --test`

An independent project inspired by Suzuki instruments.
