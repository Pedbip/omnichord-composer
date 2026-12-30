"""Launch the skill with the project interpreter without activating the environment."""

import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    python = (
        root
        / ".venv-omnichord"
        / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    if not python.exists():
        sys.exit("Execute python preparar.py na raiz do projeto antes do primeiro uso.")
    cli = root / "skills" / "omnichord-composer" / "scripts" / "omni.py"
    sys.exit(subprocess.call([str(python), "-B", str(cli), *sys.argv[1:]]))
