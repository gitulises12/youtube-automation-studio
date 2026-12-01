"""Auditoría de licencias de un proyecto y generación de créditos.

Uso:  python license_audit.py <proyecto>
Salida: reports/credits.txt (bloque para la descripción) + resumen en consola.
Código de salida 1 si hay errores que bloquean la publicación.
Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ALLOWED = re.compile(r"^(PD|PD-USGov|PD-old|CC0|CC-BY-(1\.0|2\.0|2\.5|3\.0|4\.0)|CC-BY-SA-(1\.0|2\.0|2\.5|3\.0|4\.0)|"
                     r"Pexels|Pixabay|YT-AudioLibrary|own|generated)$")
NEEDS_CREDIT = re.compile(r"^(CC-BY|YT-AudioLibrary)")
COURTESY_CREDIT = {"PD-USGov", "PD", "PD-old", "CC0"}  # no obligatorio, pero buena práctica


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    project = Path(sys.argv[1])
    regs = json.loads((project / "registers.json").read_text(encoding="utf-8-sig"))
    board_path = project / "storyboard.json"
    board = json.loads(board_path.read_text(encoding="utf-8-sig")) if board_path.exists() else {"segments": []}

    assets = {a["id"]: a for a in regs.get("assets", [])}
    used = {aid for s in board.get("segments", []) for aid in (s.get("visual") or {}).get("asset_ids", [])}
    used |= {aid for s in board.get("segments", []) for aid in (s.get("audio") or {}).get("asset_ids", [])}
    audio_reg = project / "build" / "audio_assets.json"  # música y efectos que usó la mezcla
    if audio_reg.exists():
        used |= set(json.loads(audio_reg.read_text(encoding="utf-8")))

    errors, warnings = [], []
    for aid in sorted(used - assets.keys()):
        errors.append(f"{aid} se usa en el storyboard pero no tiene registro de licencia")
    for aid in sorted(assets.keys() - used):
        warnings.append(f"{aid} registrado pero no usado (no hace falta acreditarlo)")

    required, courtesy = [], []
    for aid in sorted(used & assets.keys()):
        a = assets[aid]
        lic = a.get("license", "")
        if not ALLOWED.match(lic):
            errors.append(f"{aid}: licencia no admitida '{lic}'")
            continue
        if NEEDS_CREDIT.match(lic):
            if not a.get("attribution"):
                errors.append(f"{aid}: {lic} exige atribución y no la tiene")
            else:
                line = a["attribution"]
                if a.get("modified"):
                    line += " (modificado)"
                required.append(line)
            if lic.startswith("CC-BY-SA") and a.get("modified"):
                warnings.append(f"{aid}: CC BY-SA modificado; la adaptación queda bajo la misma licencia")
        elif lic in COURTESY_CREDIT and a.get("attribution"):
            courtesy.append(a["attribution"])
        if lic in ("Pexels", "Pixabay"):
            warnings.append(f"{aid}: {lic}; comprueba a mano que no haya personas en contexto negativo ni marcas")

    synthetic = any(assets[a].get("realistic_synthetic") for a in used & assets.keys())
    ai_any = any(assets[a].get("ai_generated") for a in used & assets.keys())

    lines = []
    if required:
        lines += ["Créditos (licencias con atribución):"] + [f"- {x}" for x in required]
    if courtesy:
        lines += ["", "Material de dominio público / CC0:"] + [f"- {x}" for x in sorted(set(courtesy))]
    out = project / "reports" / "credits.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    counts = Counter(assets[a].get("license", "?") for a in used & assets.keys())
    print("Recursos usados por licencia:", dict(counts) or "ninguno")
    print(f"Declaración de contenido sintético: {'REQUERIDA' if synthetic else 'no requerida'}"
          f"{' (hay ilustraciones IA estilizadas: mencionarlo en la descripción)' if ai_any and not synthetic else ''}")
    for e in errors:
        print(f"ERROR  {e}")
    for w in warnings:
        print(f"AVISO  {w}")
    print(f"Créditos → {out}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
