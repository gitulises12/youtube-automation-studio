"""Diagnóstico de rendimiento por vídeo frente a la mediana del canal.

Uso:  python analyze.py <analytics/videos.csv> [--json]
Formato del CSV en references/metrics.md. Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def f(row: dict, key: str) -> float | None:
    v = (row.get(key) or "").strip().replace("%", "")
    try:
        return float(v)
    except ValueError:
        return None


def diagnose(v: dict, med: dict) -> list[str]:
    out = []
    ratio = lambda k: (v[k] / med[k]) if v.get(k) is not None and med.get(k) else None  # noqa: E731
    imp, ctr, ret, spk = ratio("impressions"), ratio("ctr"), ratio("avg_pct_viewed"), ratio("subs_per_1k")
    if imp is not None and imp < 0.5:
        out.append("POCAS IMPRESIONES: revisar la demanda del tema y el arranque (CTR y retención de las primeras 48 h)")
    if ctr is not None and ctr < 0.7:
        out.append("CTR BAJO: probar otra miniatura o título")
    if ret is not None and ret < 0.8:
        out.append("RETENCIÓN BAJA: revisar el gancho y los valles en la curva de retención")
    if ctr is not None and ret is not None and ctr > 1.2 and ret < 0.8:
        out.insert(0, "PROMESA ROTA (CTR alto, retención baja): ajustar el empaquetado a lo que cumple el vídeo")
    if spk is not None and spk < 0.7 and (ret or 1) >= 0.9:
        out.append("GUSTA PERO NO FIDELIZA: reforzar la identidad y la serie")
    if (ret and ret >= 1.5) or (spk and spk >= 1.5):
        out.append("DESTACADO: analizar qué lo diferenció y replicarlo como hipótesis")
    return out or ["En línea con el canal"]


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    rows = list(csv.DictReader(Path(sys.argv[1]).open(encoding="utf-8-sig")))
    vids = []
    for r in rows:
        v = {k: f(r, k) for k in ("impressions", "ctr", "views", "avg_view_s", "duration_s", "watch_hours",
                                  "subs_gained", "returning_pct", "days")}
        v["title"] = r.get("title", r.get("video_id", "?"))
        v["avg_pct_viewed"] = (v["avg_view_s"] / v["duration_s"]) if v["avg_view_s"] and v["duration_s"] else None
        v["subs_per_1k"] = (v["subs_gained"] / v["views"] * 1000) if v["views"] and v["subs_gained"] is not None else None
        vids.append(v)
    keys = ["impressions", "ctr", "avg_pct_viewed", "subs_per_1k"]
    med = {k: statistics.median([v[k] for v in vids if v[k] is not None]) if any(v[k] is not None for v in vids)
           else None for k in keys}
    for v in vids:
        v["diagnosis"] = diagnose(v, med)
    if "--json" in sys.argv:
        print(json.dumps({"median": med, "videos": vids}, ensure_ascii=False, indent=2))
        return 0
    if len(vids) < 5:
        print(f"Aviso: solo {len(vids)} vídeos; las comparaciones son poco fiables (ruido).\n")
    print("Mediana del canal: " + " · ".join(f"{k}={med[k]:.3g}" for k in keys if med[k] is not None))
    total_h = sum(v["watch_hours"] or 0 for v in vids)
    print(f"Horas de reproducción totales en el CSV: {total_h:.0f}\n")
    for v in vids:
        pct = f"{v['avg_pct_viewed']:.0%}" if v["avg_pct_viewed"] is not None else "?"
        print(f"• {v['title'][:60]}\n  CTR {v['ctr']}% · visto {pct} · subs/1k "
              f"{v['subs_per_1k']:.1f}" if v["subs_per_1k"] is not None else f"• {v['title'][:60]}")
        for d in v["diagnosis"]:
            print(f"    → {d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
