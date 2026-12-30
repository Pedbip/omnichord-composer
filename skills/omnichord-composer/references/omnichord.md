# Omnichord • voices, frequencies, and performance

The **Suzuki OM-108** is the reference for the strumplate, ten voice pairs, rhythms, and tuning. The OM-84 supplies the historical reference for the pulse harp. Section 7 compares earlier generations.

**Reading the data.** Hardware features and limits come from [the owner’s manual, printed pages 14–52](https://www.suzukimusic.co.uk/omnichord-heaven/downloads/manuals/OM-108_Owners_Guide.pdf#page=15) and [Suzuki’s product overview](https://www.suzuki-music.co.jp/special/omnichord_om-108/en/). The note frequencies are equal-temperament calculations. The synthesis parameters and spectra below describe this software. Comparing them with an individual instrument requires isolated recordings of its outputs.

## 1. The gesture behind the sound

Choose a chord with the left hand and sweep the touch-sensitive strumplate with the right. The plate repeats three components of the chord through four octaves, ending four octaves above the first contact. Finger speed sets the spacing between attacks. Tap for a single note, alternate fingers for an arpeggio, or hold contact for a continuous voice. Sustain affects both layers, each with its own volume. [Suzuki’s playing instructions](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Play_En/Play_En-10.htm)

Page 49 of the manual groups notes **from F♯ through F**. The model starts with F♯3–F4 and preserves the order of chord degrees when a pitch wraps down an octave. This explains why the same gesture can sound different after a chord change. [Strumplate diagrams](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Appendix_En/Appendix_En-35.htm)

| Chord | Contacts 0–2 | 3–5 | 6–8 | 9–11 | 12 |
|---|---|---|---|---|---|
| G | G3 B3 D4 | G4 B4 D5 | G5 B5 D6 | G6 B6 D7 | G7 |
| C | C4 E4 G3 | C5 E5 G4 | C6 E6 G5 | C7 E7 G6 | C8 |

[strumplate.csv](strumplate.csv) lists 1,404 calculated positions, one per chord and contact. The two rows above are the published examples. The others apply the same rule. The program indexes contacts from 0 to 12.

## 2. Ten voice pairs

The pairings follow [Suzuki’s voice table](https://www.suzuki-music.co.jp/manual/om-108_en/OM-108_En/Appendix_En/Appendix_En-36.htm). The physical Omni 1 and 2 settings share an analog pulse generator. Other main voices use digital PCM samples. The [v3 engine](fidelity.md) combines synthesis with recorded chord buttons. The times below refer to the **Ten Voices** demo, which repeats a gesture in G major.

| Start | Setting and code | Main layer | Secondary layer | Playing idea |
|---|---|---|---|---|
| 0 s | Omni 1 · omni1 | Mellow pulse | Tremolo pulse | Short strum with a pulsing tail |
| 3 s | Omni 2 · omni2 | Mellow pulse | Synth strings | Leave room for the strings to swell |
| 6 s | Harp · harp | Concert harp | Synth strings | Vary the direction and reach |
| 9 s | Celeste · celeste | Struck celesta | Synth strings | Sparse high taps |
| 12 s | A. Piano · piano | Grand piano | Synth strings | Alternate quick groups and long notes |
| 15 s | Guitar · guitar | Steel-string guitar | Octave strings | Damp between strokes |
| 18 s | FM Piano · fm | Digital electric piano | Mellow synth pad | Let the pad extend the harmony |
| 21 s | Organ · organ | Organ with chorus | Octave strings | Hold notes and keep the bass clear |
| 24 s | Vibes · vibes | Vibraphone | Synth strings | Separate taps like mallet strikes |
| 27 s | Banjo · banjo | Five-string banjo | Synth strings | Alternate fingers rapidly |

With `sub` at zero, both Omni settings have the same main plate sound. Raising it adds a rhythmic fluctuation to the first and a slowly emerging layer to the second. The hardware manual identifies organ, strings, and pad as continuous sounds. Other voices decay. Turn Main down to isolate the secondary layer.

## 3. Tuning, range, and partials

The factory setting is **A4 = 440 Hz**. The OM-108 supports 434–446 Hz in 1 Hz steps. Chord and plate transposition runs from −6 to +6 semitones. The keyboard has an independent octave shift up or down. [Manual, pp. 32–36](https://www.suzukimusic.co.uk/omnichord-heaven/downloads/manuals/OM-108_Owners_Guide.pdf#page=33)

C4 is MIDI 60 and A4 is MIDI 69. In equal temperament, `f(n) = A4 × 2^((n − 69)/12)`. An octave doubles the frequency. One semitone multiplies it by approximately 1.059463. Octave labels vary between workstations. The MIDI number removes ambiguity. [UNSW music acoustics](https://newt.phys.unsw.edu.au/jw/notes.html)

| Note | MIDI | Hz at A4 = 440 | Meaning |
|---|---|---|---|
| F♯3 | 54 | 185.00 | Lower edge of the first modeled group |
| G3 | 55 | 196.00 | First contact in G, third in C |
| C4 | 60 | 261.63 | Middle C |
| E4 | 64 | 329.63 | Major third of C |
| F4 | 65 | 349.23 | Upper edge of the first group |
| A4 | 69 | 440.00 | Reference |
| A5 | 81 | 880.00 | Octave above |
| G7 | 103 | 3,135.96 | Last contact in G |
| C8 | 108 | 4,186.01 | Last contact in C |
| F8 | 113 | 5,587.65 | Last contact in F |

Each sweep spans four octaves between its endpoints. Across all roots the calculated range is F♯3 to F8 before transposition. The manual’s MIDI range of 12–120 covers several instrument functions. [frequencies.csv](frequencies.csv) includes MIDI 0–127 at all 13 reference tunings, including notes outside the plate.

### Beyond the fundamental

At A4 the pitch can stay at 440 Hz while the energy near 880, 1,320, and 1,760 Hz changes. Attack noise, decay, and modulation also shape the sound. Tremolo changes amplitude. Vibrato changes pitch. Struck metal can produce partials that fall between integer multiples of the fundamental.

**Measurements of the v3 voice generators.** The table summarizes the first 160 ms of A4 with only the main voice active. Each pair gives frequency in Hz and level in dB relative to the strongest peak in that window. A higher centroid means more weight at high frequencies.

| Voice | Three prominent peaks in Hz (dB) | Centroid in Hz |
|---|---|---|
| Omni 1 and 2 | 440.25 (0), 880.25 (−10.5), 1,320.5 (−11.0) | 1,103 |
| Harp | 440 (0), 880 (−7.5), 1,320 (−12.9) | 812 |
| Celesta | 440 (0), 1,755 (−13.0), 881 (−17.9) | 918 |
| Piano | 440 (0), 881 (−6.0), 1,322 (−12.4) | 910 |
| Guitar | 440 (0), 880 (−5.5), 1,760 (−13.3) | 970 |
| FM | 440 (0), 1,320 (−11.6), 2,200 (−19.2) | 792 |
| Organ | 440 (0), 880 (−4.2), 660 (−10.5) | 867 |
| Vibraphone | 440 (0), 1,759 (−13.6), 4,408 (−25.7) | 841 |
| Banjo | 880 (0), 440 (−1.8), 1,320 (−4.5) | 1,212 |

**Reproducing the measurements.** From the skill folder, run `python scripts/spectrum.py references` to generate [spectrum.csv](spectrum.csv) for both layers of every selector. The test holds a note for 1 s at 48 kHz with sustain 1.15 and no room or output processing. It uses Hann windows at 0–160 and 180–940 ms, with zero padding to 192,000 FFT points. The frequency grid has 0.25 Hz spacing. Actual resolving power depends on window length. The centroid uses magnitude weights. Each window retains up to eight peaks above −55 dB, separated by at least 12 Hz.

**Synthesis choices.** The v3 pulse uses band-limited tables with up to 49 harmonics, a nominal 3.6 ms attack and a decay constant of 0.51 s times sustain. The spectrum test uses contact 3 with default drift. The v2 pulse used a 29.5% duty cycle and up to 17 harmonics. Tremolo runs at 5.65 Hz and vibraphone modulation at 4.9 Hz. The FM voice uses a carrier at f and a modulator at 2f with a falling index. Celesta mixes ratios of 1, 2.003, 3.99, 5.46, and 9.1. The additive engine omits partials above 21.6 kHz. These are software settings. The [service archive](https://www.omnichord-heaven.com/service/schematics.html) includes the [OM-84 schematic](https://www.omnichord-heaven.com/service/OM-84_schematics.pdf), but it does not establish these values as factory measurements.

## 4. Buttons and 108 chords

The OM-108 has 38 physical buttons and 12 roots in fifths. Their panel order is D♭, A♭, E♭, B♭, F, C, G, D, A, E, B, F♯. The three basic rows and their combinations give nine chord qualities per root. Here is the C family. [Manual, pp. 14–16](https://www.suzukimusic.co.uk/omnichord-heaven/downloads/manuals/OM-108_Owners_Guide.pdf#page=15)

| Symbol | Physical buttons | Semitones in software | Pitch classes |
|---|---|---|---|
| C | C major | 0, 4, 7 | C E G |
| Cm | C minor | 0, 3, 7 | C E♭ G |
| C7 | C seventh | 0, 4, 10 | C E B♭ |
| Cmaj7 | C major + C seventh | 0, 4, 11 | C E B |
| Cm7 | C minor + C seventh | 0, 3, 10 | C E♭ B♭ |
| Caug | All three C rows | 0, 4, 8 | C E G♯ |
| Cdim | C major + C minor | 0, 3, 9 | C E♭ A |
| Csus4 | C major + F seventh | 0, 5, 7 | C F G |
| Cadd9 | C major + F minor | 0, 2, 7 | C D G |

[Suzuki’s FAQ](https://www.suzuki-music.co.jp/support/faq/?child_category=&keyword=&parent_category=&question_id=55236) confirms that the diminished button plays a diminished seventh without its fifth. Cdim thus contains A, C, and E♭. For add9, the manual gives the button combination. [An independent tuner check](https://www.reddit.com/r/Omnichord/comments/1ent5wx/the_om108_only_has_96_chords/) suggests the third drops out. The default layout uses C, D, G for Cadd9, with estimated contact order. Try `fifthFirst` for C, G, D or `no5` to recover the previous C, E, D layout.

## 5. Modes and accompaniment

This section describes OM-108 controls. See [the OM-84 guide](om84.md) for its ten reconstructed patterns, memory and stop behavior, and [timing and scene sync](timing.md) for beat units and variable tempo.

| Hardware control | Musical effect |
|---|---|
| Manual | Play the chord directly for a free-time introduction |
| Auto | The rhythm drives bass and chord attacks |
| Chord Hold | Keep the harmony after releasing the button |
| Rhythm Start | Begin with drums before adding bass and chords |
| Sync Start | Trigger the beat with a chord |
| Instant OFF | Stop synchronized playback. From direct Start, switch to Sync Start before stopping |
| Keyboard | Turn part of the panel into a 20-key keyboard and assign other controls to percussion |
| Classic Mode | Use OM-84 drum sounds with the selected rhythm |

The OM-108 offers ten rhythm selections. The right column describes the software’s original drum arrangements. Hardware pattern changes take effect at the next bar. [Manual, pp. 19–31 and 37–38](https://www.suzukimusic.co.uk/omnichord-heaven/downloads/manuals/OM-108_Owners_Guide.pdf#page=20)

| Style | Software arrangement |
|---|---|
| Rock 1 | Kick on beats 1 and 3 with a pickup, snare on 2 and 4 |
| Rock 2 | Anticipated kick, regular snare |
| Slow Rock | Triplet hi-hats |
| Country | Rim shots and a steady quarter-note pulse |
| Swing | Uneven triplet subdivisions |
| Disco | Four-on-the-floor kick |
| Hip Hop | Snare on beat three and fast hi-hat subdivisions |
| Funk | Displaced kick and snare accents |
| Bossa Nova | Two-bar rim pattern, conga, maracas, and anticipations |
| Waltz | Three beats with a low accent on the first |

On the instrument, hold Swing/Waltz during power-up for the classic kit. Hold Country/Bossanova during power-up to return to the normal kit. In software set `kit` to `om84` or `om108`. Each kit has 14 drum voices. Change kits per bar or program a stop event.

**Keyboard.** Omni 1 becomes monophonic with a continuous pulse and an upper-octave layer. The last key takes priority. Releasing it brings back the previous held key. Omni 2 uses a decaying pulse with an octave double. Other voices support polyphony. In drum mode with a running rhythm, holding the plate repeats hits. Buttons trigger individual sounds and the stop plate plays claps. Studio mode lets you overdub the plate and keyboard as separate takes.

**Musical modes.** Dorian and Lydian are composition choices. Try the major sixth over a minor tonic on the keyboard for Dorian color, or a raised fourth over major harmony for Lydian color. Each strumplate chord still supplies only its selected notes.

## 6. MIDI and outputs

The OM-108 has MIDI OUT. Notes travel as events. Internal audio comes through mono line out or headphones. The instrument has a 10 cm speaker and a rated output of 4.3 W. It uses eight AA batteries or a 12 V, 1 A adapter. The stereo space in the demos comes from the software mix. [Manual, pp. 39–44 and 52](https://www.suzukimusic.co.uk/omnichord-heaven/downloads/manuals/OM-108_Owners_Guide.pdf#page=40)

| Hardware preset | Channels | Use |
|---|---|---|
| 1 | 1, 2, 3 | Main voice, chord, bass |
| 2 | 1 through 4 | Adds the secondary voice |
| 3 | 1 through 4 and 10 | Includes drums |
| 4 | 1 | Strumplate or melody alone |

Presets 1–3 send Clock, Start, and Stop. Optional volume uses CC7. Release and decay use CC72 and CC75 on plate voices. The hardware implementation chart indicates no velocity sensitivity. The software’s studio preset 0 adds variable velocity, GM programs, and channels 5 and 6 for keyboard layers. Presets 1–4 follow the hardware routing. Real-time clock messages travel separately from the MIDI file.

**Drum map on channel 10.** Kick 36, rim shot 37, snare 38, claps 39, floor tom 41, closed hi-hat 42, low tom 45, open hi-hat 46, high tom 48, cymbal 49, tambourine 54, muted high conga 62, maracas 70, and claves 75. These numbers identify percussion instruments independently of the melodic frequency table.

## 7. How the models evolved

[Suzuki’s timeline](https://www.suzuki-music.co.jp/special/omnichord_om-108/en/) and the Omnichord Heaven model sheets differ in a few details that matter for historical arrangements.

- **PC-27, Tronichord or Portachord.** Predecessor of the OM-27 with a four-octave harp. Suzuki’s timeline lists 45 chords.
- **[OM-27, 1981](https://www.omnichord-heaven.com/models/om27.html).** One harp, variable sustain, 27 chords, and six styles covering rock, waltz, slow rock, Latin, foxtrot, and swing. Early units used a metal plate. Later versions used a membrane.
- **[OM-36 and OM-84, 1984](https://www.omnichord-heaven.com/models/om36-84.html).** System One has one harp. System Two blends two and adds a keyboard, chord memory, and transposition. The historical sheet lists 84 chords for the production OM-36 despite an earlier plan for 36. Rhythms include two rock styles, disco, Latin, country, march, tango, blues, swing, and waltz.
- **[OM-100 and OM-200M, 1989](https://www.omnichord-heaven.com/models/om100-200m.html).** Guitar, piano, banjo, jazz organ, flute, organ, chimes, brass, vibes, and synth. The individual sheet distinguishes 36 chords on the OM-100 from 84 on the OM-200M. The combined timeline lists 84. The 200M adds MIDI OUT, memory, transposition, and keyboard. Bossa nova replaces tango in the rhythm list.
- **[OM-150 and OM-250M, 1993](https://www.omnichord-heaven.com/models/om150-250m.html).** Omnichord, guitar, harp, banjo, strings, piano, organ, celesta, marimba, and steel drum. Both offer 84 chords. The 250M adds keyboard, memory, transposition, and MIDI. The individual sheet treats bossa nova as a rhythm. Suzuki’s timeline also lists it among the voices. This project follows the individual ten-voice sheet.
- **[OM-300, 1996](https://www.omnichord-heaven.com/models/om300.html).** Ten voice families like the previous pair, 84 chords, and MIDI. The rhythm selection includes three rock patterns, march, jazz, country, bluegrass, bossa nova, samba, and waltz.
- **QC-1 Qchord, 1999.** A separate digital product with cartridges and 100 GM tones according to Suzuki’s timeline. This synthesizer excludes the QC-1 bank.
- **[OM-108, 2024](https://suzukimusic-global.com/products_single.php?parent_cate_cd=3&products_cate_cd=34&products_cd=321).** Return of the line with analog and digital voices, sus4 and add9, keyboard, playable drums, and ten voice pairs. This model anchors the software palette.

## 8. Calibrating against a real instrument

Record line out at a fixed gain with effects off, at 48 or 96 kHz and 24 bits. Note the model, selector, tuning, and knob positions. Isolate Main and Sub. Play individual notes in low, middle, and high registers, holding and releasing each contact. Repeat at minimum, middle, and maximum sustain.

Compare the fundamental, partial ratios, attack to 90% of peak, time to fall 20 dB, and modulation rate. To check plate layout, capture MIDI channel 1, especially for add9. The skill includes `calibrate.py` for building local profiles from dry recordings. The default values remain production estimates until tested against a physical unit.
