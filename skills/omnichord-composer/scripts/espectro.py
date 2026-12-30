"""Measure our own synthesized tones, never the instrument or external audio."""

import csv
import sys
from pathlib import Path

import numpy as np
from omni import SR, VOICES, tone
from scipy.signal import find_peaks


def analyze(dest):
    dest.mkdir(exist_ok=True, parents=True)
    with (dest / "espectro.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(
            ["preset", "camada", "sintese", "janela_ms", "centroide_Hz", "pico_Hz", "dB_relativos"]
        )
        for preset, pair in VOICES.items():
            for layer, name in zip(("main", "sub"), pair):
                y = tone(name, 69, 1, 1.15, 440, 0)
                for lo, hi in [(0, 160), (180, 940)]:
                    z = y[lo * 48 : hi * 48]
                    spec = np.abs(np.fft.rfft(z * np.hanning(len(z)), n=SR * 4))
                    hz = np.arange(len(spec)) / 4
                    db = 20 * np.log10(np.maximum(spec / spec.max(), 1e-9))
                    peaks = find_peaks(db, height=-55, distance=48, prominence=5)[0]
                    centroid = np.average(hz, weights=spec)
                    for k in sorted(peaks, key=lambda j: -db[j])[:8]:
                        w.writerow(
                            [
                                preset,
                                layer,
                                name,
                                f"{lo}-{hi}",
                                round(centroid, 2),
                                hz[k],
                                round(db[k], 2),
                            ]
                        )


if __name__ == "__main__":
    analyze(Path(sys.argv[1]))
