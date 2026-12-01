"""Registra una decisión HUMANA en una puerta de aprobación.

Uso:  python approve.py <carpeta-proyecto> <script|delivery|publish> <approved|rejected> "comentario" [--back N]

Solo debe ejecutarse tras una respuesta explícita del usuario sobre este guion o vídeo
concreto. --back N devuelve el proyecto a la etapa N en caso de rechazo.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

GATE_STAGE = {"script": 5, "delivery": 15, "publish": 16}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("gate", choices=GATE_STAGE)
    ap.add_argument("decision", choices=["approved", "rejected"])
    ap.add_argument("comment")
    ap.add_argument("--back", type=int)
    a = ap.parse_args()

    path = Path(a.project) / "project.json"
    p = json.loads(path.read_text(encoding="utf-8"))
    today = dt.date.today().isoformat()
    approved = lambda g: (p["approvals"].get(g) or {}).get("decision") == "approved"  # noqa: E731
    if a.decision == "approved":
        # las puertas se abren en orden y solo cuando el trabajo previo existe
        if a.gate == "script" and p["stage"] < 5:
            print(f"No se puede aprobar el guion: el proyecto está en la etapa {p['stage']} (el guion se aprueba en la 5).")
            return 1
        if a.gate == "delivery" and (not approved("script") or p["stage"] < 15):
            print("No se puede aprobar la entrega: requiere el guion aprobado y el proyecto en la etapa 15 "
                  f"(ahora: etapa {p['stage']}, guion {'aprobado' if approved('script') else 'sin aprobar'}).")
            return 1
        if a.gate == "publish" and not approved("delivery"):
            print("No se puede aprobar la publicación sin aprobar antes la entrega.")
            return 1
    p["approvals"][a.gate] = {"decision": a.decision, "date": today, "comment": a.comment}
    gate_stage = GATE_STAGE[a.gate]
    if a.decision == "approved":
        p["stages"][str(gate_stage)]["status"] = "done"
        p["stage"] = max(p["stage"], gate_stage + 1)
    else:
        back = a.back or gate_stage
        p["stage"] = back
        p["stages"][str(back)]["status"] = "in_progress"
    p["log"].append({"date": today, "stage": p["stage"],
                     "event": f"Puerta '{a.gate}': {a.decision} — {a.comment}"})
    path.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{a.gate}: {a.decision}. Etapa actual: {p['stage']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
