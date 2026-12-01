"""Muestra el estado de todos los proyectos del estudio y la siguiente acción.

Uso:  python status.py <raíz-del-estudio> [--json]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

SKILL_BY_STAGE = {
    1: "youtube-research", 2: "youtube-research", 3: "documentary-fact-checker",
    4: "documentary-scriptwriter", 5: "documentary-scriptwriter",
    6: "cinematic-storyboard", 7: "cinematic-storyboard", 8: "voice-and-audio", 9: "voice-and-audio",
    10: "automated-video-editor", 11: "automated-video-editor",
    12: "thumbnail-and-packaging", 13: "thumbnail-and-packaging", 14: "youtube-compliance",
    15: "production-manager", 16: "production-manager", 17: "youtube-analytics",
}


def next_action(p: dict) -> str:
    stage = p.get("stage", 1)
    appr = p.get("approvals", {})
    if stage == 5 and p["stages"].get("5", {}).get("status") == "done" and not appr.get("script"):
        return "ESPERA APROBACIÓN DEL GUION (usuario)"
    if stage == 15 and p["stages"].get("15", {}).get("status") == "done" and not appr.get("delivery"):
        return "ESPERA APROBACIÓN DE LA ENTREGA (usuario)"
    status = p["stages"].get(str(stage), {}).get("status", "pending")
    if status == "blocked":
        last = next((e["event"] for e in reversed(p.get("log", [])) if e.get("stage") == stage), "")
        return f"BLOQUEADO: {last}"
    return f"etapa {stage} ({p['stages'].get(str(stage), {}).get('name', '?')}) → {SKILL_BY_STAGE.get(stage, '?')}"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    rows = []
    for pj in sorted(Path(sys.argv[1], "projects").glob("*/project.json")):
        p = json.loads(pj.read_text(encoding="utf-8"))
        rows.append({"slug": p["slug"], "title": p["title"], "stage": p.get("stage"), "next": next_action(p)})
    if "--json" in sys.argv:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    elif not rows:
        print("No hay proyectos. Crea uno con new_project.py")
    else:
        for r in rows:
            print(f"{r['slug']:40} {r['next']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
