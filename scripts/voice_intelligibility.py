"""Mide la inteligibilidad de cada muestra de voz: la transcribe con faster-whisper
y calcula la tasa de error de palabras (WER) frente al texto original.

Es un indicador objetivo de claridad, no de naturalidad ni de calidez:
la elección final de la voz sigue siendo humana.
Uso:  .venv/Scripts/python scripts/voice_intelligibility.py [modelo]   (por defecto: small)
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from voice_test import OUT, TEXTO  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def words(text: str) -> list[str]:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.findall(r"[a-zñ]+", text)


def wer(ref: list[str], hyp: list[str]) -> float:
    d = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        prev, d[0] = d[0], i
        for j, h in enumerate(hyp, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (r != h))
    return d[-1] / len(ref)


def load_audio(path: Path, sr: int = 16000):
    """Decodifica con FFmpeg a float32 mono 16 kHz (evita depender de PyAV)."""
    import subprocess

    import numpy as np
    from check_environment import find_tool

    raw = subprocess.run([find_tool("ffmpeg"), "-nostdin", "-loglevel", "error", "-i", str(path),
                          "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def main() -> int:
    from faster_whisper import WhisperModel

    model_name = sys.argv[1] if len(sys.argv) > 1 else "small"
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    ref = words(TEXTO)
    rows = []
    for wav in sorted(OUT.glob("*_norm.wav")):
        segments, _ = model.transcribe(load_audio(wav), language="es", beam_size=5)
        hyp_text = " ".join(s.text for s in segments)
        score = wer(ref, words(hyp_text))
        rows.append((score, wav.name, hyp_text.strip()))
        print(f"WER {score:6.1%}  {wav.name}")

    rows.sort()
    lines = [f"# Inteligibilidad (Whisper {model_name}, WER: menor es mejor)", "",
             "| WER | Archivo | Transcripción |", "|---|---|---|"]
    lines += [f"| {s:.1%} | {n} | {t} |" for s, n, t in rows]
    (OUT / "inteligibilidad.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
