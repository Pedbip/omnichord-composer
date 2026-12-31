"""Prepare a local environment and optionally register the skill for a project or user."""

import argparse
import filecmp
import hashlib
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "skills" / "omnichord-composer"
ENV = ROOT / ".venv-omnichord"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


# Only a known stock tree is eligible for an in-place upgrade.
V2_DIGEST = "4a66a1be19d797c5b41bcb1136159b883c83de93f59a356426ff354d8f5f8f76"
V3_DIGEST = "4eeed5f4182ebd8f00f4d26a8d026144e329a3fa34754ca146d04871f2173af1"


V410_DIGEST = "09081bb13e68a4717ee6ed2c4cfebe37464ec967624c21eae0a82ce6a7eb3fe6"
V400_DIGEST = "1544ac4b553c2b7805846c38b762a6af4162f018191e1124307341a5a1d93528"
V341_DIGEST = "aa59a72a9031851fe7c2f65f661fb92e055af32b4db3facef21b7d5fd5966666"
V340_DIGEST = "0a6d03aa394b0d16daea34ae109949d6188efe5d6def0708e2a40c39bee21ec2"
V331_DIGEST = "7d1313e29baf7ffee3f02306a4194ee0db0972c00e2a11118c8262049e619b3c"
V33_DIGEST = "c9daaac022e2a7bd7d0cecd1e69bcc87e8f11a42b79ab00554362c9f3ae95c6c"
V32_DIGEST = "22d25e0aeb5612dd32d6a64c3c5b8b81f36af63dec59a1ea6af5e34c1803005e"
V31_DIGEST = "4f9876bb5a91476c440aca5c529a397a77b2b884c86d2cd9e59690917ea22cf4"
V31_SHORT_BASS_DIGEST = "9184c2733059a939f4ba75691370d09428556b32f366ccb8e5b9f0a2c3a76f45"


def stock_release(path, files):
    value = hashlib.sha256()
    for f in sorted(files, key=lambda p: p.as_posix()):
        data = (path / f).read_bytes().replace(b"\r\n", b"\n")
        value.update(f.as_posix().encode() + b"\0" + hashlib.sha256(data).digest())
    return value.hexdigest() in {
        V2_DIGEST,
        V3_DIGEST,
        V31_DIGEST,
        V31_SHORT_BASS_DIGEST,
        V32_DIGEST,
        V33_DIGEST,
        V331_DIGEST,
        V340_DIGEST,
        V341_DIGEST,
        V400_DIGEST,
        V410_DIGEST,
    }


def register(agent, user):
    if agent == "codex":
        base = (
            Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) if user else ROOT / ".agents"
        )
    else:
        base = Path.home() / ".claude" if user else ROOT / ".claude"
    dest = base / "skills" / SOURCE.name
    if dest.exists():

        def files(path):
            return {
                p.relative_to(path)
                for p in path.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts
            }

        expected = files(SOURCE)
        if stock_release(dest, files(dest)) and not any(
            p.is_symlink() for p in [dest, *dest.rglob("*")]
        ):
            obsolete = files(dest) - expected
            shutil.copytree(
                SOURCE,
                dest,
                dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
            # The complete pre-upgrade tree matched a known, unmodified release.
            for relative in obsolete:
                (dest / relative).unlink()
            print("Updated stock installation at", dest)
            return
        if files(dest) != expected or not all(
            filecmp.cmp(SOURCE / p, dest / p, shallow=False) for p in expected
        ):
            raise SystemExit(
                f"An existing skill at {dest} differs from this copy. Your files are unchanged. "
                "Review the changes and move the existing copy before reinstalling."
            )
        print("Skill already registered at", dest)
        return
    shutil.copytree(SOURCE, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print("Skill registered at", dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=["codex", "claude", "both"])
    parser.add_argument(
        "--user",
        action="store_true",
        help="Install the skill for all projects under the current user account",
    )
    parser.add_argument(
        "--midi",
        action="store_true",
        help="Install the optional real-time MIDI output driver",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run the skill checks and render the panel demo",
    )
    args = parser.parse_args()
    if args.user and not args.agent:
        parser.error("--user requires --agent")
    if sys.version_info < (3, 10):  # noqa: UP036 - explain the minimum before installing
        parser.error("Use Python 3.10 or newer.")
    if not PYTHON.exists():
        venv.EnvBuilder(with_pip=True).create(ENV)
    deps = ["-r", str(SOURCE / "scripts" / "requirements.txt")]
    if args.midi:
        deps.append("python-rtmidi>=1.5")
    subprocess.run([str(PYTHON), "-m", "pip", "install", *deps], check=True)
    if args.test:
        base = ROOT / "output" / "test"
        subprocess.run(
            [str(PYTHON), "-B", str(SOURCE / "scripts" / "verify.py"), str(base)],
            check=True,
        )
        subprocess.run(
            [
                str(PYTHON),
                "-B",
                str(SOURCE / "scripts" / "omni.py"),
                "--score",
                str(SOURCE / "assets" / "panel.json"),
                "--out",
                str(base / "panel"),
                "--mp3",
                "--dry-midi",
            ],
            check=True,
        )
    if args.agent:
        for agent in ["codex", "claude"] if args.agent == "both" else [args.agent]:
            register(agent, args.user)
    print("Ready. To hear the voices, run python compose.py --demo --out output/voices --mp3")


if __name__ == "__main__":
    main()
