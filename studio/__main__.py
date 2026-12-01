"""CLI del motor:  python -m studio <comando> <proyecto> [opciones]

  voice      [--refresh-text] [--only S01,S02]   Etapa 8: narración por segmento
  audio                                          Etapa 9: mezcla voz + música a −14 LUFS
  edit       [--qsv] [--clips-only]              Etapa 10: montaje y exportación
  subtitles  [--model small]                     Etapa 11: subtítulos alineados
  thumbnail                                      Etapa 12: miniaturas desde export/thumbnail_spec.json
  qc                                             Control de calidad del vídeo final
  all        [--qsv]                             voice → audio → edit → subtitles → qc
"""
from __future__ import annotations

import sys
import time

from .common import Project
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    cmd, project = argv[0], Project(argv[1])
    opts = argv[2:]
    t0 = time.perf_counter()

    def opt(name, default=None):
        return opts[opts.index(name) + 1] if name in opts else default

    from . import audio, edit, qc, subtitles, thumbnail, voice
    steps = {
        "voice": lambda: voice.run(project, (opt("--only") or "").split(",") if opt("--only") else None,
                                   "--refresh-text" in opts),
        "audio": lambda: audio.run(project),
        "edit": lambda: edit.run(project, "qsv" if "--qsv" in opts else "x264", "--clips-only" in opts),
        "subtitles": lambda: subtitles.run(project, opt("--model", "small")),
        "thumbnail": lambda: thumbnail.run(project),
        "qc": lambda: qc.run(project),
    }
    order = ["voice", "audio", "edit", "subtitles", "qc"] if cmd == "all" else [cmd]
    for step in order:
        if step not in steps:
            print(f"Comando desconocido: {step}\n{__doc__}")
            return 2
        print(f"▶ {step}")
        s0 = time.perf_counter()
        steps[step]()
        print(f"  ({time.perf_counter() - s0:.1f}s)")
    print(f"Listo en {time.perf_counter() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
