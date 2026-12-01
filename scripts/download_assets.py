"""Descarga los recursos pesados que no se guardan en el repositorio.

Uso:  .venv/Scripts/python scripts/download_assets.py [--kokoro] [--piper]

Siempre: mapas de Natural Earth (dominio público) para los generadores de mapas.
--kokoro: modelo Kokoro-82M (Apache-2.0), voz rápida de respaldo (~350 MB).
--piper:  voces Piper en español (licencias en cada MODEL_CARD; ~300 MB).
El modelo de la voz principal (Qwen3-TTS) lo descarga automáticamente Hugging Face la primera vez.
Después, genera música y efectos propios con:  .venv/Scripts/python scripts/make_sfx.py
"""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "library"
UA = {"User-Agent": "youtube-automation-studio-setup/1.0"}

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
MAPS = ["ne_50m_admin_0_countries.geojson", "ne_50m_admin_1_states_provinces_lines.geojson",
        "ne_10m_rivers_lake_centerlines.geojson"]
KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
PIPER = "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/"
PIPER_VOICES = ["es_MX/claude/high/es_MX-claude-high", "es_ES/davefx/medium/es_ES-davefx-medium",
                "es_MX/ald/medium/es_MX-ald-medium"]


def get(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  ya existe   {dest.relative_to(ROOT)}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    tmp.replace(dest)
    print(f"  descargado  {dest.relative_to(ROOT)} ({dest.stat().st_size // 1024} KB)")


def main() -> int:
    print("Mapas (Natural Earth, dominio público):")
    for m in MAPS:
        get(NE + m, LIB / "maps" / m)
    if "--kokoro" in sys.argv:
        print("Kokoro-82M (Apache-2.0):")
        for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
            get(KOKORO + f, LIB / "voices" / "kokoro" / f)
    if "--piper" in sys.argv:
        print("Voces Piper en español:")
        for v in PIPER_VOICES:
            name = v.rsplit("/", 1)[1]
            for ext in (".onnx", ".onnx.json"):
                get(PIPER + v + ext, LIB / "voices" / "piper" / (name + ext))
            get(PIPER + v.rsplit("/", 1)[0] + "/MODEL_CARD", LIB / "voices" / "piper" / (name + ".MODEL_CARD.txt"))
    print("Listo. Siguiente paso: .venv/Scripts/python scripts/make_sfx.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
