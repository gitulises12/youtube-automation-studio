"""Prueba comparativa de voces TTS locales (Piper y Kokoro) en español.

Genera el mismo texto documental con cada voz, mide el factor de tiempo real
y normaliza la sonoridad con FFmpeg para comparar en igualdad de condiciones.
Uso:  .venv/Scripts/python scripts/voice_test.py
Salida: exports/voice-test/*.wav + informe.md
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_environment import find_tool  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

VOICES = ROOT / "library" / "voices"
OUT = ROOT / "exports" / "voice-test"

TEXTO = (
    "En el verano de mil novecientos once, un explorador estadounidense subió por una "
    "ladera cubierta de niebla en los Andes peruanos. Lo que encontró en la cima cambiaría "
    "para siempre lo que sabíamos sobre los incas. Pero la historia de Machu Picchu no "
    "empieza con su descubrimiento. Empieza siglos antes, con un emperador, una montaña "
    "sagrada y una pregunta que todavía no tiene respuesta: ¿por qué la abandonaron?"
)

PIPER = {
    "es_MX-claude-high": "Apache-2.0",
    "es_AR-daniela-high": "CC BY-SA 4.0 (requiere atribución)",
    "es_ES-davefx-medium": "CC0",
    "es_MX-ald-medium": "Unlicense",
}
KOKORO = {"ef_dora": "Apache-2.0", "em_alex": "Apache-2.0", "em_santa": "Apache-2.0"}


def wav_seconds(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def normalize(src: Path) -> Path:
    """Normaliza a -16 LUFS (referencia de voz) para comparar sin sesgo de volumen."""
    ffmpeg = find_tool("ffmpeg")
    dst = src.with_name(src.stem + "_norm.wav")
    subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", str(dst)], check=True)
    src.unlink()
    return dst


def run_piper(name: str) -> Path:
    from piper import PiperVoice

    voice = PiperVoice.load(str(VOICES / "piper" / f"{name}.onnx"))
    out = OUT / f"piper_{name}.wav"
    with wave.open(str(out), "wb") as wf:
        voice.synthesize_wav(TEXTO, wf)
    return out


def run_kokoro(name: str, engine) -> Path:
    import soundfile as sf

    samples, sr = engine.create(TEXTO, voice=name, speed=0.95, lang="es")
    out = OUT / f"kokoro_{name}.wav"
    sf.write(str(out), samples, sr)
    return out


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    rows = []

    jobs = [("Piper", n, lic, lambda n=n: run_piper(n)) for n, lic in PIPER.items()]
    try:
        from kokoro_onnx import Kokoro

        engine = Kokoro(str(VOICES / "kokoro" / "kokoro-v1.0.onnx"), str(VOICES / "kokoro" / "voices-v1.0.bin"))
        jobs += [("Kokoro", n, lic, lambda n=n: run_kokoro(n, engine)) for n, lic in KOKORO.items()]
    except Exception as exc:
        rows.append(("Kokoro", "-", "-", "-", "-", f"ERROR al cargar: {exc}"))

    for engine_name, voice, lic, fn in jobs:
        t0 = time.perf_counter()
        try:
            raw = fn()
            elapsed = time.perf_counter() - t0
            dur = wav_seconds(raw)
            final = normalize(raw)
            rows.append((engine_name, voice, f"{dur:.1f}", f"{elapsed:.1f}", f"{dur / elapsed:.1f}x", lic, final.name))
            print(f"OK  {engine_name:6} {voice:22} audio {dur:5.1f}s  generado en {elapsed:5.1f}s")
        except Exception as exc:
            rows.append((engine_name, voice, "-", "-", "-", lic, f"ERROR: {exc}"))
            print(f"ERR {engine_name:6} {voice:22} {exc}")

    lines = ["# Prueba de voces TTS locales", "", f"Texto: {TEXTO}", "",
             "| Motor | Voz | Audio (s) | Generación (s) | Velocidad | Licencia | Archivo |",
             "|---|---|---|---|---|---|---|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    (OUT / "informe.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0 if all("ERROR" not in r[-1] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
