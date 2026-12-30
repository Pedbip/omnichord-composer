"""Studio SMF export, OM-style preset routing and optional real-time MIDI output."""

import time

import mido

CHANNELS = {
    "main": 0,
    "chord": 1,
    "bass": 2,
    "sub": 3,
    "drums": 9,
    "key": 4,
    "keySub": 5,
}
PRESETS = {1: [0, 1, 2], 2: [0, 1, 2, 3], 3: [0, 1, 2, 3, 9], 4: [0]}
PROGRAMS = {
    "pulse": 80,
    "trem": 80,
    "steady": 80,
    "strings": 50,
    "octaves": 50,
    "pad": 89,
    "chord": 89,
    "bass": 38,
    "harp": 46,
    "celeste": 8,
    "piano": 0,
    "guitar": 25,
    "fm": 5,
    "organ": 16,
    "vibes": 11,
    "banjo": 105,
    "harp27": 46,
    "marimba": 12,
    "steeldrum": 114,
    "flute": 73,
    "brass": 61,
    "jazzorgan": 17,
    "chimes": 14,
    "synth": 81,
    "trumpet": 56,
    "harmonica": 22,
    "electricbass": 33,
    "humanvoice": 53,
    "calliope": 82,
}


def events(ev, s, dur, preset):
    routed = {}
    allowed = PRESETS.get(preset, list(CHANNELS.values()))
    vol = s.get("volumeCC", False)
    decay = s.get("decayCC", False)

    def route(ch, t, n, d, v, name, sus):
        if ch not in allowed:
            return
        if preset and not 12 <= n <= 120:
            raise ValueError(
                f"Note {n} is outside the OM-108 range (12–120). Use preset 0 for 0–127."
            )
        if preset and not decay and ch in (0, 3):
            end = min([dur, t + d + 0.3 * sus] + [z for z in ev.stops if z > t])
            d = end - t
        routed.setdefault(ch, []).append((t, n, d, v, name))

    for part, t, n, d, v, name, pan, sus in ev:
        if preset and part in ("key", "keySub", "sub"):
            continue
        route(CHANNELS[part], t, n, d, v, name, sus)
        if preset and part == "main":
            route(3, t, n, d, v, name, sus)
    if preset:
        for part, t, n, d, v, name, pan, sus in ev.raw:
            for ch in (0, 3):
                route(ch, t, n, d, v, name, sus)
        # With Main muted the strum can still be present on the secondary output.
        keys = {(t, n) for part, t, n, *_ in ev if part == "main"}
        for part, t, n, d, v, name, pan, sus in ev:
            if part == "sub" and (t, n) not in keys:
                for ch in (0, 3):
                    route(ch, t, n, d, v, name, sus)
    output = []
    for ch, data in routed.items():
        data.sort()
        future = {}
        for t, n, d, v, name in reversed(data):
            end = min(dur, t + d, future.get(n, dur))
            if end <= t:
                continue
            future[n] = t
            vel = 96 if preset else min(127, max(1, round(v * 112)))
            output.append((t, 3, mido.Message("note_on", channel=ch, note=n, velocity=vel)))
            output.append((end, 0, mido.Message("note_off", channel=ch, note=n, velocity=0)))
        last = None
        if not preset and ch != 9:
            for t, n, d, v, name in data:
                if last != name:
                    output.append(
                        (
                            t,
                            2,
                            mido.Message("program_change", channel=ch, program=PROGRAMS[name]),
                        )
                    )
                    last = name
        sent = {}
        for t, levels, sus in ev.cc:
            values = {}
            if vol:
                values[7] = levels[{0: 0, 1: 1, 2: 2, 3: 3, 4: 0, 5: 3, 9: 4}[ch]]
            if decay and ch in (0, 3, 4, 5):
                values[72] = values[75] = sus / 2.3
            for cc, amt in values.items():
                value = max(0, min(127, round(amt * 127)))
                if sent.get(cc) != value and t < dur:
                    output.append(
                        (
                            t,
                            1,
                            mido.Message("control_change", channel=ch, control=cc, value=value),
                        )
                    )
                    sent[cc] = value
    return sorted(output, key=lambda e: e[:2])


def save_midi(path, ev, s, dur):
    mid = mido.MidiFile(type=1, ticks_per_beat=960)
    clock = ev.tempo

    def tick(t):
        return round(clock.beats(t) * 960)

    tr = mid.add_track("Tempo")
    previous = 0
    for position, tempo in clock.midi_changes(dur):
        tr.append(mido.MetaMessage("set_tempo", tempo=tempo, time=position - previous))
        if position == 0:
            tr.append(
                mido.MetaMessage("time_signature", numerator=6, denominator=8, clocks_per_click=36)
                if s.get("meter") == "6/8"
                else mido.MetaMessage("time_signature", numerator=s.get("meter", 4), denominator=4)
            )
        previous = position
    tr.append(mido.MetaMessage("end_of_track", time=tick(dur) - previous))
    msgs = events(ev, s, dur, s.get("preset", 0))
    for part, ch in CHANNELS.items():
        selected = [(tick(t), order, m) for t, order, m in msgs if m.channel == ch]
        if not selected:
            continue
        track = mid.add_track(part)
        prev = 0
        active = set()
        for pos, order, msg in selected:
            # Avoid a hanging note when attacks share one quantized tick.
            if msg.type == "note_on":
                active.add(msg.note)
            elif msg.type == "note_off":
                active.discard(msg.note)
            track.append(msg.copy(time=pos - prev))
            prev = pos
        for n in active:
            track.append(mido.Message("note_off", channel=ch, note=n, velocity=0, time=0))
    mid.save(path)


def live_messages(ev, s, dur):
    preset = s.get("preset") or 1
    stream = events(ev, s, dur, preset)
    if preset != 4:
        # 24 clock messages per quarter. Do not embed MIDI real-time bytes in SMF.
        for k in range(int(ev.tempo.beats(dur) * 24) + 1):
            at = ev.tempo.at(k / 24)
            if at < dur - 1e-9:
                stream.append((at, -1, mido.Message("clock")))
        for t, what in ev.transport:
            stream.append((min(t, dur), -2, mido.Message(what)))
    if s.get("activeSense", True):
        for k in range(int(dur / 0.25) + 1):
            stream.append((0.25 * k, 4, mido.Message("active_sensing")))
    return [(t, m) for t, _, m in sorted(stream, key=lambda e: e[:2])]


def transmit(stream, port):
    if port not in mido.get_output_names():
        raise ValueError("Enter the exact name of an available MIDI output")
    active = set()
    running = False
    with mido.open_output(port) as dev:
        start = time.monotonic()
        try:
            for t, m in stream:
                time.sleep(max(0, start + t - time.monotonic()))
                dev.send(m)
                if m.type == "note_on":
                    active.add((m.channel, m.note))
                elif m.type == "note_off":
                    active.discard((m.channel, m.note))
                elif m.type in ("start", "stop"):
                    running = m.type == "start"
        finally:
            for ch, n in active:
                dev.send(mido.Message("note_off", channel=ch, note=n, velocity=0))
            if running:
                dev.send(mido.Message("stop"))
