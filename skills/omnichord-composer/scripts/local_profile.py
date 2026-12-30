"""Build and select a private Omni-84 profile from an authorized DecentSampler download."""

import argparse
import json
import math
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from calibrate import OMNI84, scan_omni84

RANGES = {"pulse": (54, 113), "trem": (54, 113), "steady": (48, 79), "bass": (36, 54)}
COUNT = sum(hi - lo + 1 for lo, hi in RANGES.values())


def home():
    return Path(os.environ.get("OMNICHORD_HOME", Path.home() / ".omnichord-composer")).expanduser()


def cache_path():
    return home() / "profiles" / "omni84-v2.json"


def discover():
    """Limit automatic discovery to the named library in two well-defined directories."""
    for folder in (home() / "inbox", Path.home() / "Downloads"):
        if folder.is_dir():
            candidates = [
                p
                for p in folder.glob("Omni-84-DecentSampler*")
                if not p.is_symlink()
                and (
                    (p.is_file() and p.suffix.lower() == ".zip")
                    or (p / "Samples" / "SonicStrings").is_dir()
                )
            ]
            if candidates:
                return max(candidates, key=lambda p: p.stat().st_mtime_ns)
    return None


def validate(data):
    if not isinstance(data, dict) or set(data) != set(RANGES):
        raise ValueError("Expected two SonicStrings layers, keyboard and bass")
    for voice, (lo, hi) in RANGES.items():
        rows = data[voice]
        if [q["note"] for q in rows] != list(range(lo, hi + 1)):
            raise ValueError(f"Missing or unexpected {voice} notes. Expected MIDI {lo} to {hi}.")
        for q in rows:
            target = 440 * 2 ** ((q["note"] - 69) / 12)
            if (
                not 0.96 * target <= q["measuredHz"] <= 1.04 * target
                or q["triggerNote"] + 12 != q["note"]
            ):
                raise ValueError(f"Unexpected pitch in {voice} at {q['note']}")
            n = len(q["weights"])
            if not (
                1 <= n <= 32
                and n == len(q["phases"]) == len(q["attackWeights"])
                and 0 < q["attack"] <= 0.25
                and 0 <= q["decay"] <= 6
                and all(
                    math.isfinite(v) for k in ("weights", "attackWeights", "phases") for v in q[k]
                )
            ):
                raise ValueError("Invalid harmonic or envelope data")
    return data


def from_zip(source):
    """Ignore package paths. Copy only known note basenames into a disposable directory."""
    with zipfile.ZipFile(source) as archive, tempfile.TemporaryDirectory() as tmp:
        seen = set()
        for item in archive.infolist():
            path = PurePosixPath(item.filename.replace("\\", "/"))
            if item.is_dir() or "__MACOSX" in path.parts or not OMNI84.fullmatch(path.name):
                continue
            if (
                path.name.lower() in seen
                or len(seen) >= COUNT
                or not 0 < item.file_size <= 8 * 1024**2
            ):
                raise ValueError("Unexpected file size, duplicate note or multiple sample sets")
            seen.add(path.name.lower())
            with archive.open(item) as src, (Path(tmp) / path.name).open("xb") as dst:
                shutil.copyfileobj(src, dst)
        if len(seen) != COUNT:
            raise ValueError(
                f"Found {len(seen)} of {COUNT} expected notes. Select the DecentSampler ZIP."
            )
        return scan_omni84(Path(tmp))


def install(source):
    source = Path(source).expanduser()
    print("Measuring local Omni-84 notes from", source.name)
    result = validate(scan_omni84(source) if source.is_dir() else from_zip(source))
    payload = json.dumps(result, allow_nan=False, indent=2)
    path = cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        new = Path(tmp) / "local.json"
        new.write_text(payload, encoding="utf-8")
        new.replace(path)
    print(f"Installed {COUNT} measured notes at {path}")
    return result


def default_profile():
    """A failed automatic import must not block offline rendering or replace a good cache."""
    try:
        if cache_path().is_file():
            return validate(json.loads(cache_path().read_text(encoding="utf-8")))
        source = discover()
        if source:
            return install(source)
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, zipfile.BadZipFile) as exc:
        print(
            f"Omni-84 calibration unavailable ({exc}). Rebuild with --omni84 PATH.", file=sys.stderr
        )
    old = cache_path().with_name("omni84-v1.json")
    if old.is_file():
        try:
            result = validate(json.loads(old.read_text(encoding="utf8")))
            print("Using previous calibration. Supply the archive to update harmonic analysis.")
            return result
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return {}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source", type=Path, nargs="?", help="DecentSampler ZIP or extracted folder"
    )
    args = parser.parse_args()
    if args.source:
        install(args.source)
    elif default_profile():
        print("Local Omni-84 calibration ready.")
    else:
        print(
            "Using stock voices. Download the Omni-84 DecentSampler ZIP to Downloads or pass its path."
        )
