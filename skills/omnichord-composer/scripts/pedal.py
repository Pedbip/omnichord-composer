"""Record press edges from an explicitly named MIDI input, then replay them offline."""

import json
import time

import mido
from tempo import TempoMap, meter_beats


def capture(score, messages, control=64):
    if not score.get("memory") or not 0 <= control <= 127:
        raise ValueError("Pedal capture requires memory and a controller number 0..127")
    bars = [dict(bar, pedal=[]) for bar in score["bars"]]
    if any("chord" in bar or "press" in bar or "chordLength" in bar for bar in bars):
        raise ValueError("Use a memory score without explicit chord or press fields")
    meter = meter_beats(score)
    clock = TempoMap(score)
    down = False
    first = None
    for at, msg in messages:
        if msg.type != "control_change" or msg.control != control:
            continue
        pressed = msg.value >= 64
        if pressed and not down:
            if first is None:
                first = at
            beat = round(clock.beats(at - first) * 960) / 960
            i, pos = divmod(beat, meter)
            if i >= len(bars):
                break
            bars[int(i)]["pedal"].append(pos)
        down = pressed
    if first is None:
        raise ValueError("No pedal presses recorded")
    return dict(score, bars=bars)


def record(score, port, control, path):
    if path.exists():
        raise FileExistsError(path)
    if port not in mido.get_input_names():
        raise ValueError("Choose an exact MIDI input name")
    end = TempoMap(score).at(len(score["bars"]) * meter_beats(score))

    def messages():
        with mido.open_input(port) as device:
            print("Press the pedal to begin at beat zero. Recording for", round(end, 2), "seconds.")
            finish = None
            while finish is None or time.monotonic() < finish:
                for msg in device.iter_pending():
                    at = time.monotonic()
                    if (
                        finish is None
                        and msg.type == "control_change"
                        and msg.control == control
                        and msg.value >= 64
                    ):
                        finish = at + end
                    yield at, msg
                time.sleep(0.001)

    result = capture(score, messages(), control)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8") as stream:
        json.dump(result, stream, indent=2)
    return result
