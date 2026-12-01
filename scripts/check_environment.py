"""Auditoría reproducible del entorno de YouTube Automation Studio.

Solo usa la biblioteca estándar. No instala nada: informa qué hay y qué falta.
Uso:  python scripts/check_environment.py [--json]
"""
from __future__ import annotations

import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]

# Herramientas de línea de comandos: (nombre, argumento de versión, ¿imprescindible?)
CLI_TOOLS = [
    ("ffmpeg", "-version", True),
    ("ffprobe", "-version", True),
    ("git", "--version", False),
    ("node", "--version", False),
    ("magick", "-version", False),
    ("piper", "--help", False),
]

# Paquetes Python previstos para las fases 5-7
PY_PACKAGES = {
    "PIL": "Pillow (imágenes, miniaturas)",
    "numpy": "numpy (audio/imágenes)",
    "faster_whisper": "faster-whisper (subtítulos locales)",
    "piper": "piper-tts (narración local)",
    "yaml": "PyYAML (configuración)",
    "requests": "requests (APIs de recursos libres)",
}

ENDPOINTS = {
    "Wikimedia Commons": "https://commons.wikimedia.org/w/api.php?action=query&meta=siteinfo&format=json",
    "Openverse": "https://api.openverse.org/v1/images/?q=test&page_size=1",
    "PyPI": "https://pypi.org/simple/pip/",
    "Hugging Face": "https://huggingface.co/api/models?limit=1",
}

MIN_FREE_GB = 30  # espacio recomendado para trabajar con comodidad


def find_tool(name: str) -> str | None:
    """Busca en PATH y, si no, en las carpetas de paquetes de winget (PATH sin recargar)."""
    path = shutil.which(name)
    if path:
        return path
    venv_bin = ROOT / ".venv" / "Scripts" / f"{name}.exe"
    if venv_bin.exists():
        return str(venv_bin)
    pkgs = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    if pkgs.is_dir():
        for hit in pkgs.glob(f"*/*/bin/{name}.exe"):
            return str(hit)
    return None


def tool_version(name: str, arg: str) -> str | None:
    path = find_tool(name)
    if not path:
        return None
    try:
        out = subprocess.run([path, arg], capture_output=True, text=True, timeout=15)
        first = (out.stdout or out.stderr).strip().splitlines()
        return first[0][:90] if first else path
    except Exception as exc:  # herramienta presente pero no responde
        return f"presente, error al ejecutar: {exc}"


def disk_free_gb(path: Path) -> float:
    return round(shutil.disk_usage(path).free / 1024**3, 1)


def ram_gb() -> float | None:
    if os.name != "nt":
        return None
    import ctypes

    class MEMSTAT(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

    stat = MEMSTAT()
    stat.dwLength = ctypes.sizeof(MEMSTAT)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
    return round(stat.ullTotalPhys / 1024**3, 1)


def endpoint_ok(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "yt-automation-studio-check/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return f"OK ({r.status})"
    except Exception as exc:
        return f"FALLO ({exc.__class__.__name__})"


def main() -> int:
    report = {
        "sistema": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "python": sys.version.split()[0],
        "cpu_logicos": os.cpu_count(),
        "ram_gb": ram_gb(),
        "disco_libre_gb": disk_free_gb(ROOT),
        "herramientas": {n: tool_version(n, a) for n, a, _ in CLI_TOOLS},
        "paquetes_python": {desc: importlib.util.find_spec(mod) is not None for mod, desc in PY_PACKAGES.items()},
        "red": {name: endpoint_ok(url) for name, url in ENDPOINTS.items()},
    }

    problemas = []
    for name, _, required in CLI_TOOLS:
        if required and not report["herramientas"][name]:
            problemas.append(f"Falta {name} (imprescindible para el montaje).")
    if report["disco_libre_gb"] < MIN_FREE_GB:
        problemas.append(f"Solo {report['disco_libre_gb']} GB libres; se recomiendan {MIN_FREE_GB} GB o más.")
    if report["ram_gb"] and report["ram_gb"] < 16:
        problemas.append(f"{report['ram_gb']} GB de RAM: usar modelos pequeños (Whisper small, Piper) y nada de difusión local.")
    report["problemas"] = problemas

    if "--json" in sys.argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    print(f"Sistema: {report['sistema']} | Python {report['python']} | "
          f"{report['cpu_logicos']} hilos | RAM {report['ram_gb']} GB | Libre {report['disco_libre_gb']} GB")
    print("\nHerramientas:")
    for name, ver in report["herramientas"].items():
        print(f"  {'OK ' if ver else '-- '} {name:8} {ver or 'no encontrado'}")
    print("\nPaquetes Python:")
    for desc, ok in report["paquetes_python"].items():
        print(f"  {'OK ' if ok else '-- '} {desc}")
    print("\nRed:")
    for name, status in report["red"].items():
        print(f"  {name:18} {status}")
    print("\nProblemas:" if problemas else "\nSin problemas bloqueantes.")
    for p in problemas:
        print(f"  ! {p}")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
