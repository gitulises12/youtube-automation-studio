"""Crea un proyecto de documental con su estructura de carpetas.

Uso:  python new_project.py <raíz-del-estudio> "<título de trabajo>" [--mode documental|dinamico] [--channel causa-raiz]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

SUBDIRS = ["research", "script", "assets/images", "assets/video", "assets/graphics",
           "audio/voice", "audio/music", "audio/sfx", "subtitles", "build", "export", "reports"]
STAGES = ["tema", "investigacion", "verificacion", "guion", "retencion", "storyboard", "recursos",
          "narracion", "audio", "montaje", "subtitulos", "miniatura", "seo", "auditoria", "entrega",
          "publicacion", "analitica"]


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:48]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("title")
    ap.add_argument("--channel", default="causa-raiz")
    ap.add_argument("--voice", default="default")
    ap.add_argument("--engine", default="qwen")
    ap.add_argument("--mode", choices=["documental", "dinamico"], default="documental",
                    help="documental = serio; dinamico = entretenimiento con dibujos animados y humor sutil")
    args = ap.parse_args()

    today = dt.date.today()
    slug = f"{today:%Y-%m}-{slugify(args.title)}"
    folder = Path(args.root) / "projects" / slug
    if folder.exists():
        print(f"Ya existe: {folder}")
        return 1
    for d in SUBDIRS:
        (folder / d).mkdir(parents=True)

    project = {
        "schema": "project/1", "slug": slug, "title": args.title, "channel": args.channel,
        "created": today.isoformat(), "mode": args.mode,
        "target_minutes": [8, 15] if args.mode == "documental" else [6, 12],
        "voice": ({"engine": args.engine, "voice": args.voice, "speed": 0.95, "lang": "es"} if args.voice != "default"
                  else {"engine": "qwen", "lang": "es", "warm": False, "options": {"threads": 8},
                        "ref_audio": "library/voices/reference/kokoro_em_alex_ref.wav"}),
        "stage": 1,
        "stages": {str(i + 1): {"name": n, "status": "in_progress" if i == 0 else "pending",
                                "updated": today.isoformat()} for i, n in enumerate(STAGES)},
        "approvals": {"script": None, "delivery": None, "publish": None},
        "youtube": {"video_id": None, "privacy": "private", "published_at": None},
        "log": [{"date": today.isoformat(), "stage": 1, "event": "Proyecto creado"}],
    }
    (folder / "project.json").write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "registers.json").write_text(json.dumps({"sources": [], "claims": [], "assets": []}, indent=2),
                                           encoding="utf-8")
    (folder / "storyboard.json").write_text(json.dumps(
        {"schema": "storyboard/1", "title": args.title,
         "style": {"palette": args.channel, "fps": 30, "resolution": [1920, 1080]}, "segments": []},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
