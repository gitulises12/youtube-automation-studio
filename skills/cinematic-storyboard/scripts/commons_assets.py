"""Busca, descarga y registra imágenes de Wikimedia Commons con su licencia real.

  python commons_assets.py search "<consulta>" [--limit 10]
  python commons_assets.py add <proyecto> "File:Nombre.jpg" [--width 2560] [--note "..."]

'search' lista candidatos con su licencia (no descarga).
'add' descarga el archivo a assets/images/ y lo añade a registers.json → assets.
Las licencias NC/ND o desconocidas se rechazan y no se descargan.
Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

API = "https://commons.wikimedia.org/w/api.php"
UA = "YouTubeAutomationStudio/0.1 (local documentary research tool)"


def api(params: dict) -> dict:
    params = {**params, "format": "json", "formatversion": "2"}
    req = urllib.request.Request(f"{API}?{urllib.parse.urlencode(params)}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def strip_html(text: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text or "")).split())


def normalize_license(short: str) -> str:
    """Convierte LicenseShortName de Commons a los códigos del estudio. 'unknown' = bloqueada."""
    s = (short or "").strip().lower()
    if not s:
        return "unknown"
    if "nc" in s.split() or "-nc" in s or "nd" in s.split() or "-nd" in s:
        return "unknown"
    if s in ("public domain", "pd") or s.startswith("pd-") or s.startswith("public domain"):
        return "PD"
    if s.startswith("cc0") or s == "cc-zero":
        return "CC0"
    m = re.match(r"cc[ -]by[ -]sa[ -](\d\.\d)", s)
    if m and m.group(1) in ("2.0", "3.0", "4.0"):
        return f"CC-BY-SA-{m.group(1)}"
    m = re.match(r"cc[ -]by[ -](\d\.\d)", s)
    if m and m.group(1) in ("2.0", "3.0", "4.0"):
        return f"CC-BY-{m.group(1)}"
    return "unknown"


def info_for(pages: list[dict], width: int) -> list[dict]:
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        short = meta.get("LicenseShortName", {}).get("value", "")
        out.append({
            "title": p.get("title"),
            "page_url": ii.get("descriptionurl"),
            "download_url": ii.get("thumburl") if width and ii.get("width", 0) > width else ii.get("url"),
            "size": f"{ii.get('width')}x{ii.get('height')}",
            "mime": ii.get("mime"),
            "author": (strip_html(meta.get("Artist", {}).get("value", ""))
                       or strip_html(meta.get("Credit", {}).get("value", ""))[:120] or "desconocido"),
            "license_raw": short,
            "license": normalize_license(short),
            "license_url": meta.get("LicenseUrl", {}).get("value", ""),
            "credit": strip_html(meta.get("Credit", {}).get("value", ""))[:200],
        })
    return out


def search(query: str, limit: int, width: int = 2560) -> list[dict]:
    data = api({"action": "query", "generator": "search", "gsrsearch": query, "gsrnamespace": 6,
                "gsrlimit": limit, "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime",
                "iiurlwidth": width})
    return info_for(data.get("query", {}).get("pages", []), width)


def lookup(title: str, width: int) -> dict | None:
    data = api({"action": "query", "titles": title, "prop": "imageinfo",
                "iiprop": "url|extmetadata|size|mime", "iiurlwidth": width})
    pages = [p for p in data.get("query", {}).get("pages", []) if not p.get("missing")]
    return info_for(pages, width)[0] if pages else None


def attribution(i: dict) -> str:
    if i["license"] in ("PD", "CC0"):
        return f"{i['title'].removeprefix('File:')} — {i['author']} ({i['license']}), Wikimedia Commons"
    return (f"\"{i['title'].removeprefix('File:')}\" por {i['author']}, {i['license_raw']} "
            f"({i['license_url']}), vía Wikimedia Commons")


def add(project: Path, title: str, width: int, note: str) -> int:
    i = lookup(title, width)
    if not i:
        print(f"No existe en Commons: {title}")
        return 1
    if i["license"] == "unknown":
        print(f"RECHAZADO: licencia no admitida o no reconocida ('{i['license_raw']}'). Revísala a mano: {i['page_url']}")
        return 1
    regs_path = project / "registers.json"
    regs = json.loads(regs_path.read_text(encoding="utf-8-sig"))
    if any(a.get("origin_url") == i["page_url"] for a in regs["assets"]):
        print("Ya registrado.")
        return 0
    n = 1 + max([int(a["id"][1:]) for a in regs["assets"] if re.fullmatch(r"A\d+", a.get("id", ""))] or [0])
    aid = f"A{n:03d}"
    ext = Path(urllib.parse.urlparse(i["download_url"]).path).suffix.lower() or ".jpg"
    safe = re.sub(r"[^a-zA-Z0-9]+", "_", i["title"].removeprefix("File:").rsplit(".", 1)[0])[:50]
    is_video = ((i.get("mime") or "").startswith("video/") or i.get("mime") == "application/ogg"
                or ext in (".ogv", ".webm", ".mp4", ".mov", ".mpg", ".mpeg"))
    kind = "video" if is_video else "images"
    rel = Path("assets") / kind / f"{aid}_{safe}{ext}"
    (project / rel).parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(i["download_url"], headers={"User-Agent": UA})
    for attempt in range(5):  # Wikimedia limita la frecuencia (429): esperar y reintentar
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                (project / rel).write_bytes(r.read())
            break
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 4:
                raise
            import time
            wait = int(exc.headers.get("Retry-After") or 0) or 5 * 2 ** attempt
            print(f"  Commons pide esperar (429); reintento en {wait}s…")
            time.sleep(wait)
    regs["assets"].append({
        "id": aid, "path": rel.as_posix(), "origin_url": i["page_url"], "author": i["author"],
        "license": i["license"], "license_url": i["license_url"], "attribution": attribution(i),
        "modified": False, "ai_generated": False, "realistic_synthetic": False,
        "notes": note or f"Commons, {i['size']}",
    })
    regs_path.write_text(json.dumps(regs, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{aid}  {rel}  [{i['license']}]  {i['author']}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=10)
    a = sub.add_parser("add")
    a.add_argument("project")
    a.add_argument("title")
    a.add_argument("--width", type=int, default=2560)
    a.add_argument("--note", default="")
    args = ap.parse_args()
    if args.cmd == "search":
        for i in search(args.query, args.limit):
            flag = "OK " if i["license"] != "unknown" else "NO "
            print(f"{flag}[{i['license']:<12}] {i['size']:>11}  {i['title']}\n      {i['author'][:80]}")
        return 0
    return add(Path(args.project), args.title, args.width, args.note)


if __name__ == "__main__":
    sys.exit(main())
