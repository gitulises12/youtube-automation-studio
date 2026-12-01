"""Instala las Skills del estudio en Claude Code y genera los ZIP para claude.ai.

Uso:  python scripts/install_skills.py [--no-install] [--no-zip]

- Copia skills/<nombre>/ a ~/.claude/skills/<nombre>/ (reemplaza la versión anterior de ESA skill;
  no toca ninguna otra).
- Genera exports/skills-zip/<nombre>.zip (carpeta de la skill en la raíz del ZIP, formato de claude.ai)
  y exports/skills-zip/youtube-automation-studio-skills.zip con todas.
Excluye __pycache__ y evals/.
"""
from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "skills"
DEST = Path.home() / ".claude" / "skills"
ZIPS = ROOT / "exports" / "skills-zip"
EXCLUDE_DIRS = {"__pycache__", "evals", "node_modules"}


def files_of(skill: Path):
    for p in sorted(skill.rglob("*")):
        rel = p.relative_to(skill)
        if p.is_file() and not any(part in EXCLUDE_DIRS for part in rel.parts) and p.suffix != ".pyc":
            yield p, rel


def main() -> int:
    skills = sorted(d for d in SRC.iterdir() if (d / "SKILL.md").exists())
    if not skills:
        print("No hay skills en", SRC)
        return 1
    if "--no-install" not in sys.argv:
        DEST.mkdir(parents=True, exist_ok=True)
        for s in skills:
            target = DEST / s.name
            if target.exists():
                shutil.rmtree(target)
            for p, rel in files_of(s):
                (target / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, target / rel)
            print(f"instalada  {target}")
    if "--no-zip" not in sys.argv:
        ZIPS.mkdir(parents=True, exist_ok=True)
        bundle = zipfile.ZipFile(ZIPS / "youtube-automation-studio-skills.zip", "w", zipfile.ZIP_DEFLATED)
        for s in skills:
            with zipfile.ZipFile(ZIPS / f"{s.name}.zip", "w", zipfile.ZIP_DEFLATED) as z:
                for p, rel in files_of(s):
                    arc = (Path(s.name) / rel).as_posix()
                    z.write(p, arc)
                    bundle.write(p, arc)
            print(f"zip        {ZIPS / (s.name + '.zip')}")
        bundle.close()
        print(f"paquete    {ZIPS / 'youtube-automation-studio-skills.zip'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
