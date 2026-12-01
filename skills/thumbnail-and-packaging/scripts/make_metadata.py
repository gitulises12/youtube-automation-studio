"""Genera export/metadata.json y export/description.txt a partir de export/packaging.json.

Uso:  python make_metadata.py <proyecto>

packaging.json:
{"title": "...", "title_alternatives": [...], "hook": ["línea 1", "línea 2"], "context": "párrafo",
 "chapters": [{"at": "S01", "title": "..."}, ...], "tags": [...], "hashtags": ["#..."],
 "ai_note": "Narración con voz sintética.", "source_ids": ["F01", ...]}

Los capítulos usan los tiempos REALES de build/timeline.json (tras el montaje). Los créditos salen de
reports/credits.txt (license_audit.py). privacy_status siempre "private". Solo biblioteca estándar.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def mmss(t: float) -> str:
    t = int(t)
    return f"{t // 60}:{t % 60:02d}" if t < 3600 else f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    p = Path(sys.argv[1])
    pk = json.loads((p / "export" / "packaging.json").read_text(encoding="utf-8"))
    tl_path = p / "build" / "timeline.json"
    if not tl_path.exists():
        print("Falta build/timeline.json: ejecuta antes el montaje (los capítulos necesitan tiempos reales).")
        return 1
    starts = {r["id"]: r["start"] for r in json.loads(tl_path.read_text(encoding="utf-8"))}
    regs = json.loads((p / "registers.json").read_text(encoding="utf-8"))
    sources = {s["id"]: s for s in regs["sources"]}
    errors = []
    if len(pk["title"]) > 60:
        errors.append(f"Título de {len(pk['title'])} caracteres (máx. 60): «{pk['title']}»")
    chapters = []
    for ch in pk["chapters"]:
        if ch["at"] not in starts:
            errors.append(f"Capítulo en segmento inexistente {ch['at']}")
            continue
        chapters.append((starts[ch["at"]], ch["title"]))
    chapters.sort()
    if chapters and chapters[0][0] != 0:
        errors.append("El primer capítulo debe empezar en 0:00")
    if len(chapters) < 3:
        errors.append("YouTube exige al menos 3 capítulos")
    for (a, _), (b, t) in zip(chapters, chapters[1:]):
        if b - a < 10:
            errors.append(f"Capítulo «{t}» a menos de 10 s del anterior")
    credits = (p / "reports" / "credits.txt")
    if not credits.exists():
        errors.append("Falta reports/credits.txt: ejecuta youtube-compliance/scripts/license_audit.py")
    if errors:
        for e in errors:
            print("ERROR ", e)
        return 1
    lines = list(pk["hook"]) + ["", pk["context"], "", "📑 Capítulos"]
    lines += [f"{mmss(t)} {title}" for t, title in chapters]
    lines += ["", "📚 Fuentes principales"]
    for sid in pk.get("source_ids", []):
        s = sources[sid]
        lines.append(f"- {s['title']} — {s.get('author', '')} ({s.get('date', '')}). {s.get('url', '')}".replace(" ()", ""))
    lines += ["", "🎞️ Imágenes, música y créditos", credits.read_text(encoding="utf-8").strip(),
              "Diagramas, mapas y gráficos: elaboración propia (mapas base: Natural Earth, dominio público).", "",
              "ℹ️ " + pk.get("ai_note", "Documental basado en las fuentes citadas."), "", " ".join(pk.get("hashtags", []))]
    description = "\n".join(lines).strip() + "\n"
    if len(description) > 5000:
        print(f"ERROR  La descripción tiene {len(description)} caracteres (máx. 5000)")
        return 1
    meta = {"title": pk["title"], "title_alternatives": pk.get("title_alternatives", []), "description": description,
            "tags": pk.get("tags", []), "category_id": 27, "default_language": "es", "default_audio_language": "es",
            "made_for_kids": False, "contains_synthetic_media": bool(pk.get("contains_synthetic_media", False)),
            "privacy_status": "private", "thumbnail": "export/thumbnail.png",
            "thumbnail_alternatives": sorted(x.name for x in (p / "export").glob("thumbnail_*.png")),
            "captions": "subtitles/es.srt", "chapters": [{"start": mmss(t), "title": ti} for t, ti in chapters]}
    (p / "export" / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (p / "export" / "description.txt").write_text(description, encoding="utf-8")
    print(f"metadata.json · título {len(pk['title'])} car. · {len(chapters)} capítulos · descripción {len(description)} car.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
