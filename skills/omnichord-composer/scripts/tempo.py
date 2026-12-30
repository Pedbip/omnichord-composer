"""Quarter-note timeline shared by the renderer, sequencer and MIDI clock."""

from bisect import bisect_right
from math import log1p

PPQ = 960


def meter_beats(score):
    """The JSON and MIDI clock both count quarter notes, including in 6/8."""
    value = score.get("meter", 4)
    return 3 if value == "6/8" else value


def bpm(value):
    if type(value) not in (int, float) or not 20 <= value <= 300:
        raise ValueError("Use a numeric BPM between 20 and 300")
    return value


class TempoMap:
    """Store changes on the MIDI grid. Linear-in-beats ramps use 24 slices per quarter."""

    def __init__(self, score):
        meter = meter_beats(score)
        if type(meter) is not int or meter not in (3, 4):
            raise ValueError("Use meter 3, 4 or 6/8")
        bars = score["bars"]
        current = bpm(score.get("bpm", 90))
        steps = {}
        last = -1
        for index, beat, value in score.get("tempoMap", []):
            if (
                type(index) is not int
                or not 0 <= index < len(bars)
                or type(beat) not in (int, float)
                or not 0 <= beat < meter
            ):
                raise ValueError("tempoMap entries need a zero-based bar and beat inside the score")
            tick = round(beat * PPQ)
            stamp = index * meter * PPQ + tick
            if stamp <= last or tick >= meter * PPQ:
                raise ValueError("tempoMap positions must increase on the 960 PPQ grid")
            steps.setdefault(index, {})[tick / PPQ] = bpm(value)
            last = stamp

        points = {0: current}
        for i, bar in enumerate(bars):
            start = meter * i
            changes = steps.get(i, {})
            if ("bpm" in bar and 0 in changes) or ("endBpm" in bar and changes):
                raise ValueError(
                    "Ambiguous tempo. Keep tempoMap changes outside ramps and duplicate starts."
                )
            current = bpm(bar.get("bpm", current))
            if "endBpm" in bar:
                target = bpm(bar["endBpm"])
                delta = (target - current) / (24 * meter)
                if delta:
                    for j in range(24 * meter):
                        # Logarithmic mean preserves elapsed time up to MIDI rounding.
                        points[start + j / 24] = delta / log1p(delta / (current + j * delta))
                else:
                    points[start] = current
                current = target
                points[start + meter] = current
            else:
                points[start] = current
                for offset, current in changes.items():
                    points[start + offset] = current

        self.positions, self.seconds, self.rates = [], [], []
        for beat, rate in points.items():
            if self.rates and self.rates[-1] == rate:
                continue
            self.seconds.append(self.at(beat) if self.rates else 0.0)
            self.positions.append(beat)
            self.rates.append(rate)

    def at(self, beat):
        i = max(0, bisect_right(self.positions, beat) - 1)
        return self.seconds[i] + (beat - self.positions[i]) * (60 / self.rates[i])

    def beats(self, seconds):
        i = max(0, bisect_right(self.seconds, seconds) - 1)
        return self.positions[i] + (seconds - self.seconds[i]) / (60 / self.rates[i])

    def gate(self, start, length):
        if len(self.rates) == 1:
            return length * (60 / self.rates[0])
        return self.at(start + length) - self.at(start)

    def midi_changes(self, duration):
        previous = None
        for pos, at, rate in zip(self.positions, self.seconds, self.rates):
            if at >= duration:
                break
            micros = round(60_000_000 / rate)
            if micros != previous:
                yield round(pos * PPQ), micros
                previous = micros
