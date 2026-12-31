# Compose with Stylophone and synths

For a synth triggered by another Composer skill, see [ensemble routing](ensemble.md). Set `followPart` to the guest ID instead of `follow`. Available synth voices are `cross`, `pad`, `sub`, `arp`, `pluck`, `saw` and `blip`. The stylus voices are `classic`, `bass` and `lead`.

An Omnichord score can include a `stylophone` object or load a separate Stylophone Composer JSON file. The partner engine renders the stylus and synths. The Omnichord engine coordinates timing, exports the notes and combines the recordings offline. Neither engine requires a virtual MIDI cable, a DAW, a connected instrument or a live MIDI port.

## First session

Start with [Signal Lights](../assets/signal-lights.json). Its eight bars at 100 BPM take 19.2 seconds. The final 1.8 seconds let the instruments decay. Listen for the stylus answering the first sweep. The pad and arpeggiator use the same three notes as the selected button. The low synth holds the root. Change one chord in a copy and render again to hear all three synth parts change.

From the Omnichord Composer repository, run `python setup.py` once. With both skills installed under the same skills directory, the following command finds the companion automatically. Otherwise pass `--stylophone-dir PATH` pointing to a trusted [Stylophone Composer](https://github.com/Pedbip/stylophone-composer) checkout or extracted skill folder. Both scripts use the Omnichord environment and the same core Python dependencies.

```sh
python compose.py --score skills/omnichord-composer/assets/signal-lights.json --out output/lights --mp3
```

The installed skill also works directly. Run `python scripts/omni.py --score assets/signal-lights.json --out output/lights --mp3` from its folder with the environment interpreter. Use a fresh prefix each time. The script leaves existing renders untouched.

## Build a joint score

Use quarter-note beats from zero in 4/4, 3/4 and 6/8. For `"meter":"6/8"` set the meter on the Omnichord score only. Its companion uses three quarter notes per bar. The adapter restores the 6/8 MIDI conductor and keeps a timing sidecar. Define `bpm`, `meter`, `a4`, `tail` and optional total `seconds` once. A field supplied by just one score is shared. Conflicting settings are rejected. The Omnichord bar count sets the grid. Use empty arrays for rests on the Stylophone side. Shorter tracks can stop early. Keep release time at the end and use the common range of 20–300 BPM, 3 or 4 quarter notes per bar and A4 from 434 to 446 Hz. Total audio length must be 1–600 seconds. Set `preset` to 0 or omit it for complete studio MIDI.

```json
{
  "bpm": 96, "meter": 4, "tail": 1.4, "model": "om84", "mode": "manual",
  "bars": [
    {"chord": "Am7", "sweeps": [[0,0,5,0.46,0.75]]},
    {"chord": "Fmaj7", "sweeps": [[0,1,5,0.4,0.68]]}
  ],
  "stylophone": {
    "echo": 0,
    "tracks": [
      {"name":"Answer", "voice":"classic", "bars":[
        [[1,"C4",0.45],[1.75,"E4",0.58],[2.75,"A4",0.8,0.68,12]],
        [[1,"G4",0.33],[1.5,"E4",0.4],[2.25,"F4",1.25,0.72,10]]
      ]},
      {"voice":"pad", "follow":"chords", "gain":0.25},
      {"voice":"sub", "follow":"root", "gain":0.38}
    ]
  },
  "duetMix": {"omnichordDb":0, "stylophoneDb":-3, "lufs":-17}
}
```

Hand-write a melody for `classic`, `lead` or `bass` using the [partner score guide](https://github.com/Pedbip/stylophone-composer/blob/main/skills/stylophone-composer/references/score.md). For a synth-only arrangement, remove the stylus track. Write independent synth `bars` or specify one `follow` source per synth track. Up to eight partner tracks are available in the baseline engine.

| Source | What the synth plays | Example |
|---|---|---|
| `chords` | The three physical plate tones in degree order, including wrapped pitches and the selected add9 layout | `{"voice":"arp","follow":"chords","step":0.5,"shift":12}` |
| `root` | One low root per held chord in the Omnichord bass register | `{"voice":"sub","follow":"root"}` |
| `plate` | Actual main strumplate attacks, including timing and dynamics | `{"voice":"pluck","follow":"plate","shift":-12}` |
| `bass` | The played bass line including written and automatic patterns | `{"voice":"saw","follow":"bass","gain":0.22}` |

- Held chord and root routing follow button timing, transpose, memory, stops and `chordLength`. They retrigger at each bar boundary and work with `pad:0`. They do not copy the auto rhythm stabs. Use `root` for a bass synth when no bass events exist. Avoid doubling the low end unintentionally.
- Plate and bass routing need actual audible events on the corresponding Omnichord lane. Retriggering a note ends its previous synth gate. Generated events use 960 ticks per quarter note. `shift` changes routed notes by −48 to +48 semitones. Keep the resulting notes in C1–C7. For the highest contacts try `shift:-24`.
- For an independent Stylophone part omit `follow` and provide `bars`. Select voices available in the installed partner version. The included example uses the baseline `classic`, `pad`, `arp` and `sub`.
- Each part renders with its own audio output and effects. `duetMix` changes the balance after the two renderers normalize their audio. Levels accept −60 to +12 dB. The final target accepts −35 to −8 LUFS with a 0.8 sample peak ceiling for both stems and the sum.

## Exchange with another agent

```sh
python compose.py --score skills/omnichord-composer/assets/signal-lights.json --export-stylophone --out output/exchange
python compose.py --score output/harp.json --stylophone-score output/lead.json --out output/pair --mp3
```

The first command needs only Omnichord Composer. It writes `output/exchange.stylophone.json`, a plain Stylophone score with explicit pitches. The other agent can open it directly and run `python compose.py --score path/to/exchange.stylophone.json --out output/reply --stems` in the Stylophone repository to obtain individual synth and stylus stems. Regenerate the exchange after a harmony change. Keep hand edits in a separate file. The second command pairs a standalone Omnichord score with a companion score. Omit the embedded `stylophone` block when supplying a second file.

## Files and checks

- `.wav` and optional `.mp3` contain the stereo mix. `.omnichord.wav` and `.stylophone.wav` are synchronized stereo stems at 48 kHz and 24 bits. Sum them at unity for the mix, allowing for 24-bit rounding.
- `.mid` uses a single tempo track. The partner uses MIDI channels 7, 8, 9, 11–15 as needed. Channel 10 stays available for Omnichord drums. `.omnichord.mid` and `.stylophone.mid` retain their native routing. The MIDI files carry notes, not the final audio balance.
- `.stylophone.json` is the expanded partner score. `.stylophone.tabs.txt` appears for a stylus performance. Keep the original joint JSON as the editable source.
- `python setup.py --test` checks score expansion even without the companion. When both skills are discoverable it also checks audio alignment, the stem sum, MIDI channel separation and tab export. Live MIDI flags are for solo scores only.

## Variable tempo

Keep [tempo changes](om84.md#change-tempo-during-a-cue) on the Omnichord side. The adapter expands synth patterns on the regular beat grid, then retimes the partner's strokes and slide contacts before synthesis. All three MIDI files carry the conductor track. Notes retain their original pitch.

Keep `.stylophone.tempo.json` beside `.stylophone.json` when exchanging a score with changing BPM. The plain JSON alone plays at a constant reference speed in standalone Stylophone Composer. Use `--stylophone-score` on a matching Omnichord score without an embedded partner to recover the timing. Explicit Omnichord tempo changes take precedence. The adapter uses the installed Python companion's score, mix and MIDI functions. Use a trusted installation.
