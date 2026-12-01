"""Biblioteca de sonido REAL del estudio: grabaciones de Openverse (Freesound/Jamendo) + UI CC0 de uisfx.

Reglas (las mismas que la Skill openverse-sfx): solo licencias CC0, CC BY o dominio público (PDM); solo fuentes
freesound y jamendo; una búsqueda por tipo de sonido (límite anónimo ~200/día); cada archivo con su atribución.
Los efectos cortos se normalizan por PICO a −3 dBTP (nunca loudnorm en un efecto corto); la música la nivela la mezcla.

Uso:
  .venv/Scripts/python -m studio.sfx_library build            # descarga/actualiza todo lo de SOURCES
  .venv/Scripts/python -m studio.sfx_library build --only whoosh,ding
  .venv/Scripts/python -m studio.sfx_library uisfx <ruta a uisfx/sounds> [--pack cinematic]
  .venv/Scripts/python -m studio.sfx_library list
Salida: library/sfx/real/*.wav, library/music/real/*.wav y los catálogos (library/sfx|music/catalog.json),
con las entradas reales delante de las sintetizadas (prioridad).
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .common import LIBRARY, ffmpeg_stderr, run_ffmpeg

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

API = "https://api.openverse.org/v1/audio/"
UA = {"User-Agent": "youtube-automation-studio/1.0 (sound library builder)"}
LICENSES = "cc0,by,pdm"

#: etiqueta → (consulta, fuente, duración mínima s, duración máxima s, tipo, cuántas guardar)
SOURCES = {
    # efectos (one-shots grabados)
    "whoosh": ("whoosh", "freesound", 0.3, 2.5, "sfx", 3),
    "thud": ("impact thud", "freesound", 0.2, 2.5, "sfx", 2),
    "tick": ("clock ticking", "freesound", 3.0, 20.0, "sfx", 1),
    "rumble": ("deep rumble earthquake", "freesound", 2.0, 15.0, "sfx", 1),
    "paper": ("page turn paper", "freesound", 0.3, 3.0, "sfx", 2),
    "typing": ("keyboard typing", "freesound", 1.0, 8.0, "sfx", 1),
    "camera": ("camera shutter", "freesound", 0.1, 2.0, "sfx", 1),
    "boing": ("boing cartoon", "freesound", 0.2, 2.0, "sfx", 1),
    "water": ("water rushing river", "freesound", 5.0, 40.0, "sfx", 1),
    "crowd": ("crowd murmur", "freesound", 5.0, 40.0, "sfx", 1),
    # música (pistas completas)
    "playful": ("happy upbeat acoustic", "jamendo", 60.0, 300.0, "music", 2),
    "investigation": ("chill ambient", "jamendo", 60.0, 400.0, "music", 2),
    "tension_low": ("dark cinematic", "jamendo", 60.0, 400.0, "music", 2),
    "aftermath": ("sad piano", "jamendo", 60.0, 400.0, "music", 2),
}
#: uisfx (CC0): cue de la interfaz → etiqueta del motor
UISFX_MAP = {"press": "pop", "select": "pop", "success": "ding", "notification": "ding", "swipe": "whoosh_ui",
             "error": "error", "complete": "ding"}


def license_code(lic: str, ver: str | None) -> str:
    lic = (lic or "").lower()
    if lic == "cc0":
        return "CC0"
    if lic == "pdm":
        return "PD"
    if lic == "by":
        v = (ver or "4.0").strip()
        return f"CC-BY-{v if '.' in v else v + '.0'}"
    return "unknown"


def api_search(query: str, source: str, page_size: int = 20) -> list[dict]:  # anónimo: máx. 20 por página
    params = {"q": query, "license": LICENSES, "source": source, "page_size": page_size, "mature": "false"}
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(params), headers=UA)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r).get("results", [])
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))
    return []


def download(url: str, dest: Path) -> Path:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)
    return dest


def peak_db(path: Path) -> float:
    err = ffmpeg_stderr(["-i", path, "-af", "volumedetect", "-f", "null", "-"])
    m = re.search(r"max_volume:\s*(-?[\d.]+) dB", err)
    return float(m.group(1)) if m else 0.0


def to_wav(src: Path, dest: Path, kind: str) -> None:
    """Convierte a WAV 48 kHz. Efectos: recorte de silencio inicial y pico a −3 dB (no loudnorm)."""
    if kind == "sfx":
        tmp = dest.with_suffix(".tmp.wav")
        run_ffmpeg(["-i", src, "-af", "silenceremove=start_periods=1:start_threshold=-50dB", "-ar", 48000, "-ac", 1, tmp])
        gain = -3.0 - peak_db(tmp)
        run_ffmpeg(["-i", tmp, "-af", f"volume={gain:.2f}dB", "-ar", 48000, "-ac", 1, dest])
        tmp.unlink()
    else:
        run_ffmpeg(["-i", src, "-ar", 48000, "-ac", 2, dest])


def load_catalog(kind: str) -> tuple[Path, list[dict]]:
    p = LIBRARY / ("sfx" if kind == "sfx" else "music") / "catalog.json"
    return p, (json.loads(p.read_text(encoding="utf-8")) if p.exists() else [])


def save_catalog(path: Path, cat: list[dict]) -> None:
    # las grabaciones reales primero: el motor coge la primera entrada de cada etiqueta
    cat.sort(key=lambda c: (c["tag"], 0 if c.get("real") else 1))
    path.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")


def build(only: set[str] | None = None) -> int:
    added = 0
    for tag, (query, source, dmin, dmax, kind, keep) in SOURCES.items():
        if only and tag not in only:
            continue
        cat_path, cat = load_catalog(kind)
        have = [c for c in cat if c["tag"] == tag and c.get("real")]
        if len(have) >= keep:
            print(f"  {tag:14} ya tiene {len(have)} grabaciones reales")
            continue
        results = api_search(query, source)
        ok = [r for r in results if r.get("url") and r.get("duration")
              and dmin * 1000 <= r["duration"] <= dmax * 1000
              and license_code(r.get("license"), r.get("license_version")) != "unknown"
              and not any(c.get("origin_url") == r.get("foreign_landing_url") for c in cat)]
        folder = LIBRARY / ("sfx" if kind == "sfx" else "music") / "real"
        folder.mkdir(parents=True, exist_ok=True)
        for r in ok[: keep - len(have)]:
            ext = Path(urllib.parse.urlparse(r["url"]).path).suffix or ".mp3"
            raw = folder / f"{tag}_{r['id'][:8]}{ext}"
            wav = folder / f"{tag}_{r['id'][:8]}.wav"
            try:
                download(r["url"], raw)
                to_wav(raw, wav, kind)
            except Exception as exc:  # noqa: BLE001 — una descarga fallida no detiene la biblioteca
                print(f"  {tag:14} ✗ {r.get('title', '')[:40]}: {exc}")
                continue
            finally:
                raw.unlink(missing_ok=True)
            lic = license_code(r["license"], r.get("license_version"))
            cat.append({"file": f"real/{wav.name}", "tag": tag, "license": lic, "real": True,
                        "author": r.get("creator") or "desconocido", "title": r.get("title", ""),
                        "attribution": r.get("attribution") or f"\"{r.get('title')}\" por {r.get('creator')} ({lic})",
                        "license_url": r.get("license_url", ""), "origin_url": r.get("foreign_landing_url", ""),
                        "source": r.get("source"), "duration_s": round(r["duration"] / 1000, 2),
                        "notes": f"Openverse · {r.get('source')} · consulta «{query}»"})
            added += 1
            print(f"  {tag:14} ✓ {lic:10} {r['duration'] / 1000:6.1f}s  {r.get('title', '')[:45]} — {r.get('creator', '')}")
        save_catalog(cat_path, cat)
        time.sleep(1.0)  # cortesía con el límite anónimo de la API
    return added


def fetch_id(audio_id: str, tag: str, kind: str, dest_dir: Path | None = None, catalog: bool = True) -> dict | None:
    """Descarga UNA pista concreta de Openverse por su id (tras elegirla escuchando con Earshot) y la cataloga."""
    req = urllib.request.Request(API + audio_id + "/", headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        meta = json.load(r)
    lic = license_code(meta.get("license"), meta.get("license_version"))
    if lic == "unknown" or meta.get("source") not in ("freesound", "jamendo"):
        print(f"  ✗ {audio_id}: licencia o fuente no permitida ({meta.get('license')}, {meta.get('source')})")
        return None
    folder = dest_dir or (LIBRARY / ("sfx" if kind == "sfx" else "music") / "real")
    folder.mkdir(parents=True, exist_ok=True)
    ext = Path(urllib.parse.urlparse(meta["url"]).path).suffix or ".mp3"
    raw, wav = folder / f"{tag}_{audio_id[:8]}{ext}", folder / f"{tag}_{audio_id[:8]}.wav"
    try:
        download(meta["url"], raw)
        to_wav(raw, wav, kind)
    finally:
        raw.unlink(missing_ok=True)
    entry = {"file": f"real/{wav.name}", "tag": tag, "license": lic, "real": True,
             "author": meta.get("creator") or "desconocido", "title": meta.get("title", ""),
             "attribution": meta.get("attribution") or "", "license_url": meta.get("license_url", ""),
             "origin_url": meta.get("foreign_landing_url", ""), "source": meta.get("source"),
             "duration_s": round((meta.get("duration") or 0) / 1000, 2), "notes": f"Openverse · {meta.get('source')} · id {audio_id}"}
    if catalog:
        cat_path, cat = load_catalog(kind)
        if not any(c.get("origin_url") == entry["origin_url"] and c["tag"] == tag for c in cat):
            cat.append(entry)
        save_catalog(cat_path, cat)
    print(f"  ✓ {tag:12} {lic:10} {entry['title'][:45]} — {entry['author']}")
    return entry


def import_uisfx(sounds_dir: Path, pack: str = "cinematic") -> int:
    """Copia cues de uisfx (CC0) de un 'pack' como efectos de interfaz de la modalidad dinámica."""
    cat_path, cat = load_catalog("sfx")
    folder = LIBRARY / "sfx" / "uisfx"
    folder.mkdir(parents=True, exist_ok=True)
    n = 0
    for cue, tag in UISFX_MAP.items():
        src = sounds_dir / pack / f"{cue}.mp3"
        if not src.exists():
            continue
        dest = folder / f"{pack}_{cue}.wav"
        to_wav(src, dest, "sfx")
        if not any(c["file"] == f"uisfx/{dest.name}" for c in cat):
            cat.append({"file": f"uisfx/{dest.name}", "tag": tag, "license": "CC0", "real": True,
                        "author": "uisfx (Romain Simon)", "title": f"{pack}/{cue}", "attribution": "",
                        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                        "origin_url": "https://uisfx.com", "notes": "uisfx · CC0 · sonido de interfaz"})
        n += 1
    save_catalog(cat_path, cat)
    return n


def main(argv: list[str]) -> int:
    if not argv or argv[0] == "list":
        for kind in ("sfx", "music"):
            _, cat = load_catalog(kind)
            print(f"{kind}: " + ", ".join(f"{c['tag']}{'*' if c.get('real') else ''}" for c in cat))
        print("(* = grabación real o CC0 externa; el resto, síntesis propia)")
        return 0
    if argv[0] == "build":
        only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
        print(f"Añadidos: {build(only)}")
        return 0
    if argv[0] == "add":  # add <id> <tag> [sfx|music]
        fetch_id(argv[1], argv[2], argv[3] if len(argv) > 3 else "sfx")
        return 0
    if argv[0] == "uisfx":
        pack = argv[argv.index("--pack") + 1] if "--pack" in argv else "cinematic"
        print(f"uisfx importados: {import_uisfx(Path(argv[1]), pack)}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
