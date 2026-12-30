"""OM-84 panel behavior and CC0 Chordian default rhythm controls. See references/om84.md."""

import json
from pathlib import Path

PATTERNS = json.loads(
    (Path(__file__).resolve().parents[1] / "assets/om84-patterns.json").read_text(encoding="utf8")
)
# Relative lane levels for the bundled energy-normalized hits. Local banks
# use the same reference energy so the score balance carries across kits.
DRUM_ROWS = {
    "kick": (36, 0.94),
    "click": (37, 1.70),
    "hat": (42, 0.26),
    "ride": (49, 0.72),
    "snare": (38, 0.65),
}
BUTTONS = {"M": "", "m": "m", "7": "7", "M7": "maj7", "m7": "m7", "Mm": "dim", "Mm7": "aug"}


def chord_symbol(value):
    if isinstance(value, list):
        root, buttons = value
        if buttons not in BUTTONS:
            raise ValueError("Choose an OM-84 button combination M, m, 7, M7, m7, Mm or Mm7")
        return root + BUTTONS[buttons]
    return value


def pattern(style, cycle, root, quality, fill=False, compound=False):
    """Use four steps per quarter in native meters. Preserve legacy 4/4 cycle lengths."""
    grid = PATTERNS[style]
    resolution = 4 if compound else {"blues": 6, "swing": 3}.get(style, 4)
    meter = 3 if style == "waltz" or compound else 4
    count = meter * resolution
    offset = cycle * count % len(grid["pitch"])
    third = (
        4
        if quality in ("", "maj", "7", "M7", "maj7", "aug")
        else 5
        if quality in ("sus4", "add9")
        else 3
    )
    notes = {0: 36 + root, 2: 43 + root, 3: 36 + root + third}
    hits, chords, bass = [], [], []
    for i in range(offset, offset + count):
        beat = (i - offset) / resolution
        if not fill or beat < meter - 1:
            for row, (note, level) in DRUM_ROWS.items():
                if grid[row][i] == "x":
                    hits.append((beat, note, level))
        for row in ("bass", "chord"):
            lane = grid[row]
            if lane[i] not in "x+":
                continue
            # Trigger/release pairs carry an explicit gate. One-shots decay freely.
            duration = 0.4 if row == "chord" else 0.62
            if lane[i] == "+":
                duration = (lane.index("-", i + 1) - i) / resolution
            if row == "chord":
                chords.append((beat, duration))
            else:
                bass.append((beat, notes[int(grid["pitch"][i])], duration))
    if fill:
        hits.extend((meter - 1 + j / 4, n, 0.62 + 0.06 * j) for j, n in enumerate((38, 48, 45, 41)))
    return hits, chords, bass


class Playback:
    """Playback/Enter, Repeat and a single optional Skip marker. A dash is a blank slot."""

    def __init__(self, score):
        self.slots = [chord_symbol(item) for item in score.get("memory", [])]
        self.index = 0
        self.mark = score.get("skipTo")
        if self.mark is not None and (
            type(self.mark) is not int or not 0 <= self.mark < len(self.slots)
        ):
            raise ValueError("skipTo must be a zero-based memory slot")
        self.loop = score.get("memoryRepeat", False)
        self.manual = any("pedal" in bar for bar in score["bars"])
        if self.manual and not self.slots:
            raise ValueError("Pedal cues require memory")

    def spans(self, bar, meter, held):
        if any(k in bar for k in ("press", "chord", "chordLength")):
            raise ValueError("Use pedal cues alone to advance chord memory")
        changes = {0: held}
        last = -1
        for cue in bar.get("pedal", []):
            beat, action = cue if isinstance(cue, list) else (cue, "enter")
            if type(beat) not in (int, float) or not last <= beat < meter or beat < 0:
                raise ValueError("Pedal cues must be ordered within the bar")
            last = beat
            if action == "repeat":
                self.index = 0
                continue
            if action == "skip" and self.mark is not None:
                self.index = self.mark
            elif action != "enter":
                raise ValueError("Use enter, repeat or skip with a skipTo marker")
            if self.loop and self.index == len(self.slots):
                self.index = 0
            if self.index < len(self.slots):
                chord = self.slots[self.index]
                self.index += 1
                changes[beat] = None if chord == "-" else chord
        return [(start, end, changes[start]) for start, end in zip(changes, [*changes, meter][1:])]
