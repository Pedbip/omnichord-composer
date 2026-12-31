# Sessions across the Composer skills

Start with [Night Crossing](../assets/night-crossing.json), an original 22.2-second score with all nine engines. The regular Omnichord engine controls chords and timing. Each companion interprets its own native score in a separate offline process. Only the engines you select are required.

## Before writing

1. Run `python scripts/omni.py --companions`. From a repository checkout you can use `python compose.py` instead. A null path means the companion is unavailable. Locate its marketplace installation or pass `--composer-dir name=/trusted/path` for a checkout or standalone skill. Repeat this flag for multiple partners. The JSON cannot choose executable paths.
2. Read the selected companion's `SKILL.md` and `references/score.md` using the path above. Consult the installed catalogs for patches, playable pitches and articulations. Avoid inferring a parameter from another engine's notation.
3. Use one key, meter, tempo and bar plan. Decide who carries the melody in each phrase. Give the low register to one part at a time. Rest the other parts between answers. Keep the requested players and the user's existing notes. If a companion is missing, save its editable part and report the missing installation.
4. Use the Omnichord virtual environment with the selected skills' `scripts/requirements.txt`. Chiptune requires Node.js 18+ on PATH. MP3 encoding for the ensemble uses SoundFile. The other Python engines run with the same interpreter as Omnichord. No MIDI device is opened.

The search order is an explicit path, sibling skills, Codex, Claude and user-level agent skill folders, then matching Pedbip plugin caches. Check the selected paths before rendering. A marketplace listing alone does not install an engine.

## Choose the players

| JSON name and repository | What to write in its native score | Arrangement tip |
|---|---|---|
| [handpan](https://github.com/Pedbip/handpan-composer) | `tracks` with instrument, scale and bars of `[beat,field,velocity,technique]`. Check field numbers or note names for each handpan, Hang, pantam or tongue drum. | Leave time for the metal to ring. Double selected hits with a short pluck. |
| [liven-ambient](https://github.com/Pedbip/liven-ambient-composer) | Drone, pad, atmos and noise in `layers`. Steps start at 1. Multiply local note lengths by `step` to convert them to quarter notes. Preserve motion, DICE, routing and locks. | Use a slow layer under an exposed sweep. |
| [kaossilator](https://github.com/Pedbip/kaossilator-composer) | KO-1 program, scale, key, gate, loop and tracks of touches with `at`, `dur` and either `xy` or fixed `x` and `y`. | Answer the stylus with a short XY phrase. Check register and loop length. |
| [chiptune](https://github.com/Pedbip/chiptune-composer) | A numeric bar count and tracks with a patch ID. Notes use `[start,duration,pitch,velocity,bend]`. Preserve chip, FM, BeepBox and JummBox parameters. | Leave a rest after a fast chip figure. |
| [handmusic](https://github.com/Pedbip/handmusic-composer) | Body percussion, claps, snaps, steps or tabletop patterns in repeated track bars. Keep native instrument IDs such as `@palma`. | Trigger a fixed synth pitch from percussion attacks. |
| [seaboard](https://github.com/Pedbip/seaboard-composer) | Model, tone and notes with per-note Strike, Press, Glide, Slide and Lift curves where supported. Preserve MPE and controller data. | Keep independent bends on separate ports. |
| [theremin](https://github.com/Pedbip/theremin-composer) | Model, tone and phrases with continuous pitch and volume contours, glides and vibrato. | Give the solo space. Use the native part for pitch bends. |
| [stylophone](https://github.com/Pedbip/stylophone-composer) | Put stylus and synth tracks in the top-level `stylophone` object. Use `classic`, `bass` or `lead` for stylus. See [duets](duets.md) for slides, tabs and synth followers. | Alternate lead lines with the harp. |
| [omnichord](https://github.com/Pedbip/omnichord-composer) | Use the ordinary [score fields](score.md) at the root. Keep `panelOnly` on unless creative combinations are requested. | Use the plate as a clock for a pluck or as a quiet response to the lead. |

## Start with two instruments

This example uses hand percussion to play a Stylophone synth bass without an audible Omnichord. The guide provides two bars of timing. Turn `includeOmnichord` on to add the chord harp.

```json
{
  "bpm": 108, "includeOmnichord": false,
  "bars": [{"chord":"Dm"},{"chord":"Gm"}],
  "ensemble": {
    "hands": {
      "composer":"handmusic", "gainDb":-4,
      "score":{"body_only":true,"room":0,"tracks":[
        {"name":"Hands","repeat":2,"bars":[[[0,"@palma"],[1.5,"@estalo"],[3,"@palma"]]]}
      ]}
    }
  },
  "stylophone":{"tracks":[
    {"voice":"cross","followPart":"hands","triggerNote":38,"triggerGate":0.21}
  ]}
}
```

## Routing and time

- Add `ensemble` with 1–24 unique lowercase part IDs. Each part has a `score` object in the partner's native format. If its ID differs from the engine name, add `composer`. Multiple instances of one engine can have different native tracks and controls. Keep nested scores standalone. Place Omnichord and Stylophone only at the root.
- `at` is the entry point in quarter notes from zero, independent of the native score's internal time units. `gainDb` trims that stem from −60 to +12 dB, default −6. Use `duetMix.omnichordDb` and `duetMix.stylophoneDb` for the two root parts. `mixLufs` targets the final level, default −17 unless overridden by `duetMix.lufs`. A common peak ceiling protects all stems.
- Omit guest BPM to inherit the local rate. A Handpan part starting at zero inherits the tempo map, including ramps. Theremin receives tempo changes relative to its start. These engines and Stylophone share the session A4. For other companions use 440 Hz and check each engine's tuning. Other engines use their native clocks. Split a part at BPM boundaries using separate IDs when its attacks span a change. Use `freeTime:true` for a deliberate independent clock such as an ambient bed. It still starts at `at`. Audio is never pitch-shifted to force a duration.
- A normal score needs `bars` even with `includeOmnichord:false`. A silent guide can use `[{},{}]` in studio mode. The total length is 1–600 seconds including `tail`. Leave time for the slowest release. MIDI attacks beyond the ending fail validation. Longer audio tails are faded at the boundary.
- Use up to eight Stylophone tracks. The synth choices are `cross`, `pad`, `sub`, `arp`, `pluck`, `saw` and `blip`. Use `follow` for Omnichord `chords`, `root`, `plate` or `bass`. Use `followPart` with a guest ID for note attacks from its MIDI. Leave out `bars` on a follower track. Independent tracks can still use handwritten bars.
- `followPart` reads sounding MIDI notes and velocities across the guest's channels. `triggerGate` sets a fresh length in beats, default 0.32. `shift` transposes by semitones. `triggerNote` assigns one MIDI pitch before transposition. Keep the result within MIDI 24–96. Repeated notes end the previous gate. Simultaneous identical attacks merge. Bends, XY curves, expression and original gate lengths stay with the guest. They do not transfer to the synth.
- For a duo with only Omnichord and Stylophone use the [existing duet workflow](duets.md). The ensemble workflow is offline and does not use live ports, pedal capture, external cabinet IR or score-only exchange.

## Render and check

```sh
python scripts/omni.py --companions
python scripts/omni.py --score assets/night-crossing.json --out output/night --mp3
python scripts/check_ensemble.py output/night
```

Use a fresh directory. The render contains `mix.wav`, optional `mix.mp3`, `mix.mid`, `session.json`, a manifest, aligned stereo WAV stems, native scores and native MIDI files. The session MIDI uses 960 ticks per quarter and distinct MIDI ports so expression channels can overlap safely. If a DAW ignores port metadata, route each instrument separately. The individual MIDI files and native scores start on their local clocks. Apply `startSeconds` from the manifest when importing them. The mixed MIDI and all WAV stems already include the offsets.

Keep any generated source credits and check each library's recording instructions. Share the full session, mix, separate WAVs and MIDI. Keep private source banks local. Run the checker on the supplied nine-engine demo to verify note placement, port isolation, stem summation and a separate seven-track synth render.
