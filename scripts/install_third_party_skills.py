"""Instala en ~/.claude/skills las Skills de terceros que usa el estudio (ver third_party/README.md).

Uso:  .venv/Scripts/python scripts/install_third_party_skills.py [--only gsap,earshot,...]

- Las incluidas en third_party/skills (MIT) se copian tal cual.
- Las demás se descargan con git de su repositorio oficial y se fijan al commit revisado.
Solo reemplaza las Skills que instala; no toca ninguna otra.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
VENDORED = ROOT / "third_party" / "skills"
DEST = Path.home() / ".claude" / "skills"

#: grupo → (repositorio, commit revisado, carpeta de skills dentro del repo, skills o None = todas)
REMOTE = {
    "real-sfx": ("https://github.com/Clipwing/skills.git", "edbefcbc3474869e6cc1e8a7ca583b0efd0dab7e", "skills",
                 ["real-sfx"]),
    "remotion": ("https://github.com/remotion-dev/skills.git", "10b5cd071dbddba63e0cf14f651a0dea529eae53", "skills",
                 None),
    "hyperframes": ("https://github.com/heygen-com/hyperframes.git", "571d5c164bc85cdd5fe360cfcc74f2de0e509af1",
                    "skills", None),
}


def quote_description(skill_md: Path) -> None:
    """Algunas descripciones contienen ': ' y rompen el YAML de la cabecera: se entrecomillan."""
    t = skill_md.read_text(encoding="utf-8")
    m = re.match(r"---\r?\n(.*?)\r?\n---", t, re.S)
    if not m:
        return
    lines = []
    for line in m.group(1).splitlines():
        k, _, v = line.partition(": ")
        if k == "description" and v and not v.startswith(('"', "'", ">", "|")):
            line = f"{k}: {json.dumps(v, ensure_ascii=False)}"
        lines.append(line)
    skill_md.write_text("---\n" + "\n".join(lines) + "\n---" + t[m.end():], encoding="utf-8")


def install(src: Path) -> None:
    dest = DEST / src.name
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    quote_description(dest / "SKILL.md")
    print(f"  ✓ {src.name}")


def main(argv: list[str]) -> int:
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    DEST.mkdir(parents=True, exist_ok=True)
    if only is None or "vendored" in only:
        print("Incluidas (MIT):")
        for d in sorted(p for p in VENDORED.iterdir() if (p / "SKILL.md").exists()):
            install(d)
    for group, (url, commit, sub, names) in REMOTE.items():
        if only and group not in only:
            continue
        print(f"{group} ({url} @ {commit[:7]}):")
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            subprocess.run(["git", "-C", str(repo), "fetch", "-q", "--depth", "1", url, commit], check=True)
            subprocess.run(["git", "-C", str(repo), "checkout", "-q", "FETCH_HEAD"], check=True)
            base = repo / sub
            for d in sorted(p for p in base.iterdir() if (p / "SKILL.md").exists()):
                if names is None or d.name in names:
                    install(d)
    print("Listo. Reinicia Claude Code para que cargue las Skills.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
