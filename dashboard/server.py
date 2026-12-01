"""Panel local de YouTube Automation Studio (solo biblioteca estándar).

Uso:  .venv/Scripts/python dashboard/server.py [--port 8765] [--no-browser]
Escucha SOLO en 127.0.0.1. Lee las carpetas de projects/ y reutiliza los scripts de las Skills.
Las aprobaciones registradas aquí son decisiones humanas (las hace quien pulsa el botón).
"""
from __future__ import annotations

import csv
import importlib.util
import json
import mimetypes
import re
import subprocess
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = ROOT / "projects"
SK = ROOT / "skills"
PY = sys.executable
ENV = {**__import__("os").environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
HTML = Path(__file__).with_name("index.html")
SAFE_EXT = {".mp4", ".png", ".jpg", ".jpeg", ".webp", ".wav", ".srt", ".vtt", ".md", ".json", ".txt", ".ttf", ".csv"}
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,80}$")
mimetypes.add_type("text/vtt", ".vtt")
mimetypes.add_type("font/ttf", ".ttf")


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


validate_mod = load(SK / "production-manager/scripts/validate.py", "validate")
status_mod = load(SK / "production-manager/scripts/status.py", "status")


def read_json(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
        return default


def read_text(p: Path) -> str | None:
    try:
        return p.read_text(encoding="utf-8")
    except (FileNotFoundError, UnicodeDecodeError):
        return None


def project_dir(slug: str) -> Path:
    if not SLUG_RE.match(slug):
        raise PermissionError("slug inválido")
    d = (PROJECTS / slug).resolve()
    if d.parent != PROJECTS.resolve() or not (d / "project.json").exists():
        raise FileNotFoundError(slug)
    return d


def summary(d: Path) -> dict:
    meta = read_json(d / "project.json", {})
    val = validate_mod.validate(d)
    exports = d / "export"
    return {
        "slug": meta.get("slug", d.name), "title": meta.get("title", d.name), "stage": meta.get("stage"),
        "test": bool(meta.get("test")), "mode": meta.get("mode", "documental"), "next": status_mod.next_action(meta) if meta.get("stages") else "?",
        "approvals": meta.get("approvals", {}), "errors": len(val["errors"]), "warnings": len(val["warnings"]),
        "minutes": val["info"].get("est_minutes"), "has_video": (exports / "final.mp4").exists(),
        "thumbnail": "export/thumbnail.png" if (exports / "thumbnail.png").exists() else None,
        "created": meta.get("created"),
    }


def detail(d: Path) -> dict:
    meta = read_json(d / "project.json", {})
    board = read_json(d / "storyboard.json", {"segments": []})
    regs = read_json(d / "registers.json", {"sources": [], "claims": [], "assets": []})
    timeline = {r["id"]: r for r in read_json(d / "build" / "timeline.json", [])}
    thumbs = sorted(p.name for p in (d / "export").glob("thumbnail*.png")) if (d / "export").exists() else []
    images = {a["id"]: a["path"] for a in regs.get("assets", [])
              if Path(a.get("path", "")).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")}
    return {
        "meta": meta, "summary": summary(d), "validation": validate_mod.validate(d),
        "segments": [{"id": s.get("id"), "part": s.get("part"), "narration": s.get("narration"),
                      "seconds": (timeline.get(s.get("id")) or {}).get("duration") or s.get("est_seconds"),
                      "visual": (s.get("visual") or {}).get("type"),
                      "description": (s.get("visual") or {}).get("description"),
                      "asset": images.get(((s.get("visual") or {}).get("asset_ids") or [None])[0]),
                      "claims": s.get("claim_ids", [])} for s in board.get("segments", [])],
        "registers": regs,
        "docs": {k: read_text(d / p) for k, p in {
            "brief": "research/brief.md", "notes": "research/notes.md", "script": "script/script.md",
            "factcheck": "script/factcheck.md", "qc": "reports/qc.md", "compliance": "reports/compliance.md",
            "credits": "reports/credits.txt", "delivery": "reports/production-report.md"}.items()},
        "metadata": read_json(d / "export" / "metadata.json"),
        "thumbnails": thumbs,
        "video": (d / "export" / "final.mp4").exists(),
        "subtitles": (d / "subtitles" / "es.vtt").exists(),
    }


def analytics() -> dict:
    csv_path = ROOT / "analytics" / "videos.csv"
    if not csv_path.exists():
        return {"available": False}
    out = subprocess.run([PY, str(SK / "youtube-analytics/scripts/analyze.py"), str(csv_path), "--json"],
                         capture_output=True, text=True, encoding="utf-8", env=ENV)
    data = json.loads(out.stdout) if out.returncode == 0 else {"error": out.stderr[-500:]}
    lessons = read_text(ROOT / "analytics" / "lessons.md")
    return {"available": True, **data, "lessons": lessons}


class Handler(BaseHTTPRequestHandler):
    server_version = "StudioPanel/1.0"

    def log_message(self, fmt, *args):  # silencioso salvo errores
        if args and str(args[1]).startswith(("4", "5")):
            sys.stderr.write(f"{self.address_string()} {fmt % args}\n")

    # ── utilidades ──
    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path):
        if not path.is_file() or path.suffix.lower() not in SAFE_EXT:
            return self.send_json({"error": "no encontrado"}, 404)
        size = path.stat().st_size
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        if rng and (m := re.match(r"bytes=(\d*)-(\d*)", rng)):
            if m.group(1):
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
            else:
                start = max(0, size - int(m.group(2)))
            end = min(end, size - 1)
            self.send_response(HTTPStatus.PARTIAL_CONTENT)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        with path.open("rb") as f:
            f.seek(start)
            remaining = end - start + 1
            try:
                while remaining > 0:
                    chunk = f.read(min(1 << 16, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
            except (ConnectionResetError, BrokenPipeError):
                pass

    def allowed_hosts(self) -> set[str]:
        port = self.server.server_address[1]
        return {f"127.0.0.1:{port}", f"localhost:{port}"}

    def host_ok(self) -> bool:
        """Defensa frente a DNS rebinding: solo se atiende si Host es exactamente 127.0.0.1/localhost:puerto."""
        return self.headers.get("Host", "") in self.allowed_hosts()

    def same_origin(self) -> bool:
        """POST: exige un Origin de la lista permitida (no se compara con Host, que el atacante controla)."""
        origin = self.headers.get("Origin")
        return bool(origin) and origin in {f"http://{h}" for h in self.allowed_hosts()}

    # ── rutas ──
    def do_GET(self):
        if not self.host_ok():
            return self.send_json({"error": "host no permitido"}, 403)
        try:
            self._get()
        except Exception as exc:  # noqa: BLE001
            self.send_json({"error": f"Error interno: {exc.__class__.__name__}: {exc}"}, 500)

    def _get(self):
        path = unquote(urlparse(self.path).path)
        try:
            if path in ("/", "/index.html"):
                body = HTML.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                return self.wfile.write(body)
            if path == "/api/projects":
                dirs = sorted((p.parent for p in PROJECTS.glob("*/project.json")), reverse=True)
                return self.send_json([summary(d) for d in dirs])
            if m := re.fullmatch(r"/api/project/([^/]+)", path):
                return self.send_json(detail(project_dir(m.group(1))))
            if path == "/api/analytics":
                return self.send_json(analytics())
            if path == "/api/channel":
                return self.send_json({"config": read_text(ROOT / "config" / "channel.yaml")})
            if m := re.fullmatch(r"/file/([^/]+)/(.+)", path):
                d = project_dir(m.group(1))
                target = (d / m.group(2)).resolve()
                if d not in target.parents:  # evita salir de la carpeta del proyecto
                    lib = (ROOT / "library").resolve()
                    if lib not in target.parents:
                        return self.send_json({"error": "ruta no permitida"}, 403)
                return self.send_file(target)
            if m := re.fullmatch(r"/fonts/([A-Za-z0-9-]+\.ttf)", path):
                return self.send_file(ROOT / "library" / "fonts" / m.group(1))
            return self.send_json({"error": "no encontrado"}, 404)
        except PermissionError as exc:
            return self.send_json({"error": str(exc)}, 403)
        except FileNotFoundError:
            return self.send_json({"error": "proyecto no encontrado"}, 404)

    def do_POST(self):
        if not self.host_ok():
            return self.send_json({"error": "host no permitido"}, 403)
        try:
            self._post()
        except Exception as exc:  # noqa: BLE001
            self.send_json({"error": f"Error interno: {exc.__class__.__name__}: {exc}"}, 500)

    def _post(self):
        if not self.same_origin():
            return self.send_json({"error": "origen no permitido"}, 403)
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads((self.rfile.read(length) or b"{}").decode("utf-8"))
        except UnicodeDecodeError:
            return self.send_json({"error": "El cuerpo de la petición debe ir en UTF-8"}, 400)
        except json.JSONDecodeError:
            return self.send_json({"error": "JSON inválido"}, 400)
        try:
            if path == "/api/projects":
                title = str(body.get("title", "")).strip()
                if not 3 <= len(title) <= 120:
                    return self.send_json({"error": "El título debe tener entre 3 y 120 caracteres"}, 400)
                mode = body.get("mode", "documental")
                if mode not in ("documental", "dinamico"):
                    return self.send_json({"error": "modalidad inválida"}, 400)
                r = subprocess.run([PY, str(SK / "production-manager/scripts/new_project.py"), str(ROOT), title,
                                    "--mode", mode],
                                   capture_output=True, text=True, encoding="utf-8", env=ENV)
                if r.returncode != 0:
                    return self.send_json({"error": r.stdout.strip() or r.stderr[-300:]}, 400)
                return self.send_json({"slug": Path(r.stdout.strip()).name}, 201)
            if m := re.fullmatch(r"/api/project/([^/]+)/approve", path):
                d = project_dir(m.group(1))
                gate, decision = body.get("gate"), body.get("decision")
                comment = str(body.get("comment", "")).strip()
                if gate not in ("script", "delivery", "publish") or decision not in ("approved", "rejected"):
                    return self.send_json({"error": "puerta o decisión inválida"}, 400)
                if decision == "rejected" and not comment:
                    return self.send_json({"error": "Un rechazo necesita un comentario con el motivo"}, 400)
                args = [PY, str(SK / "production-manager/scripts/approve.py"), str(d), gate, decision,
                        comment or "Aprobado desde el panel"]
                if body.get("back"):
                    args += ["--back", str(int(body["back"]))]
                r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", env=ENV)
                if r.returncode != 0:
                    return self.send_json({"error": r.stdout.strip() or r.stderr[-300:]}, 400)
                return self.send_json({"ok": True, "message": r.stdout.strip()})
            return self.send_json({"error": "no encontrado"}, 404)
        except PermissionError as exc:
            return self.send_json({"error": str(exc)}, 403)
        except FileNotFoundError:
            return self.send_json({"error": "proyecto no encontrado"}, 404)


def main() -> int:
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8765
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Panel en {url}  (Ctrl+C para cerrar)")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
