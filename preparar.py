"""Prepare a local environment and optionally register the skill for a project or user."""

import argparse
import filecmp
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


def register(agent, user):
    if agent == "codex":
        base = (
            Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
            if user
            else ROOT / ".agents"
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
        if files(dest) != expected or not all(
            filecmp.cmp(SOURCE / p, dest / p, shallow=False) for p in expected
        ):
            raise SystemExit(
                f"Há uma versão diferente em {dest}. Cópia preservada. "
                "Compare as alterações e mova a anterior antes de reinstalar."
            )
        print("Skill já registrada em", dest)
        return
    shutil.copytree(SOURCE, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print("Skill registrada em", dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agente", choices=["codex", "claude", "ambos"])
    parser.add_argument(
        "--usuario",
        action="store_true",
        help="Instalar para todos os projetos deste usuário",
    )
    parser.add_argument(
        "--midi",
        action="store_true",
        help="Adicionar o driver para saída MIDI em tempo real",
    )
    parser.add_argument(
        "--testar",
        action="store_true",
        help="Auditar a skill e gerar a demonstração do painel",
    )
    args = parser.parse_args()
    if args.usuario and not args.agente:
        parser.error("--usuario requer --agente")
    if sys.version_info < (3, 10):  # noqa: UP036 - explain the minimum before installing
        parser.error("Use Python 3.10 ou superior.")
    if not PYTHON.exists():
        venv.EnvBuilder(with_pip=True).create(ENV)
    deps = ["-r", str(SOURCE / "scripts" / "requirements.txt")]
    if args.midi:
        deps.append("python-rtmidi>=1.5")
    subprocess.run([str(PYTHON), "-m", "pip", "install", *deps], check=True)
    if args.testar:
        base = ROOT / "saida" / "teste"
        subprocess.run(
            [str(PYTHON), "-B", str(SOURCE / "scripts" / "verificar.py"), str(base)],
            check=True,
        )
        subprocess.run(
            [
                str(PYTHON),
                "-B",
                str(SOURCE / "scripts" / "omni.py"),
                "--score",
                str(SOURCE / "assets" / "painel.json"),
                "--out",
                str(base / "Painel"),
                "--mp3",
                "--dry-midi",
            ],
            check=True,
        )
    if args.agente:
        for agent in ["codex", "claude"] if args.agente == "ambos" else [args.agente]:
            register(agent, args.usuario)
    print(
        "Pronto. Para ouvir os timbres, execute python compor.py --demo --out saida/timbres --mp3"
    )


if __name__ == "__main__":
    main()
