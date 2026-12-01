"""Herramientas de guion.

  python script_tools.py render <proyecto>   → script/script.md (guion legible para revisar)
  python script_tools.py check  <proyecto>   → revisión mecánica de estilo y ritmo

Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

WPS = 2.5
MAX_WORDS_SENTENCE = 30
FILLER = ["increíble", "impactante", "no vas a creer", "literalmente", "básicamente",
          "en este video", "en este vídeo", "sin más preámbulos", "como todos sabemos",
          "hola a todos", "bienvenidos"]


def load_board(project: Path) -> dict:
    return json.loads((project / "storyboard.json").read_text(encoding="utf-8-sig"))


def fmt_time(sec: float) -> str:
    return f"{int(sec // 60)}:{int(sec % 60):02d}"


def render(project: Path) -> Path:
    board = load_board(project)
    lines = [f"# {board.get('title', project.name)}", ""]
    t = 0.0
    total_words = 0
    part = None
    for s in board.get("segments", []):
        if s.get("part") != part:
            part = s.get("part")
            lines += [f"## {str(part).upper()}", ""]
        n = len(re.findall(r"\w+", s.get("narration", "")))
        total_words += n
        est = s.get("est_seconds") or n / WPS
        v = s.get("visual") or {}
        lines.append(f"**[{s.get('id')}] {fmt_time(t)}–{fmt_time(t + est)}** · _{v.get('type', '?')}: "
                     f"{v.get('description', '')}_")
        lines.append("")
        lines.append(s.get("narration", ""))
        refs = s.get("claim_ids", []) + s.get("source_ids", [])
        if refs:
            lines.append(f"<sub>Refs: {', '.join(refs)}</sub>")
        lines.append("")
        t += est
    lines.insert(1, f"_Duración estimada: {fmt_time(t)} · {total_words} palabras · "
                    f"{len(board.get('segments', []))} segmentos_")
    out = project / "script" / "script.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text) if s.strip()]


def check(project: Path) -> list[str]:
    board = load_board(project)
    issues = []
    segs = board.get("segments", [])
    openers = []
    for s in segs:
        sid = s.get("id")
        narr = s.get("narration", "")
        low = narr.lower()
        for f in FILLER:
            if f in low:
                issues.append(f"{sid}: relleno o muletilla '{f}'")
        for sent in sentences(narr):
            n = len(re.findall(r"\w+", sent))
            if n > MAX_WORDS_SENTENCE:
                issues.append(f"{sid}: frase de {n} palabras (máx. {MAX_WORDS_SENTENCE}): «{sent[:70]}…»")
        if re.search(r"\b[A-ZÁÉÍÓÚ]{2,}\b", narr):
            issues.append(f"{sid}: posible sigla ({', '.join(set(re.findall(r'\b[A-ZÁÉÍÓÚ]{2,}\b', narr)))}); "
                          f"revisa la pronunciación para TTS")
        if "..." in narr:
            issues.append(f"{sid}: puntos suspensivos; usa punto y frase corta")
        first = sentences(narr)[:1]
        if first:
            openers.append((sid, " ".join(first[0].lower().split()[:2])))
    for (a, x), (b, y) in zip(openers, openers[1:]):
        if x == y:
            issues.append(f"{a}/{b}: empiezan igual («{x}…»); varía la estructura")
    if segs:
        hook = segs[0].get("est_seconds") or 0
        if hook > 30:
            issues.append(f"Gancho de {hook}s (>30s)")
        first_words = segs[0].get("narration", "").lower()
        if any(w in first_words for w in ("bienvenidos", "hola", "en este vídeo", "en este video")):
            issues.append("El gancho empieza con un saludo o anuncio; empieza por la tensión")
    return issues


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[1] not in ("render", "check"):
        print(__doc__)
        return 2
    project = Path(sys.argv[2])
    if sys.argv[1] == "render":
        print(render(project))
        return 0
    issues = check(project)
    for i in issues:
        print(f"- {i}")
    print(f"\n{len(issues)} observaciones")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
