"""Explora variantes de voz cálida (mezclas de estilos Kokoro + procesado tipo radio) y mide inteligibilidad.

Uso:  .venv/Scripts/python scripts/voice_variants.py
Salida: exports/voice-variants/*.wav + informe.md
Las mezclas con voces inglesas pueden introducir acento: el WER de Whisper lo detecta.
"""
from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from studio.common import run_ffmpeg  # noqa: E402
from studio.voice import WARM_CHAIN, blend_style  # noqa: E402
from voice_intelligibility import load_audio, wer, words  # noqa: E402
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

OUT = ROOT / "exports" / "voice-variants"
TEXTO = ("El siete de noviembre de mil novecientos cuarenta, un puente de acero empezó a retorcerse como si "
         "fuera de goma. No había tormenta. Y sin embargo, en menos de una hora, ochocientos cincuenta y tres "
         "metros de ingeniería moderna terminaron en el fondo del estrecho. Lo más inquietante es que alguien "
         "ya lo había advertido.")

VARIANTS = {
    # nombre: (mezcla {voz: peso}, velocidad, procesado cálido)
    "01_alex_base": ({"em_alex": 1.0}, 0.95, False),
    "02_alex_calida": ({"em_alex": 1.0}, 0.92, True),
    "03_alex70_michael30": ({"em_alex": 0.7, "am_michael": 0.3}, 0.92, True),
    "04_alex70_onyx30": ({"em_alex": 0.7, "am_onyx": 0.3}, 0.92, True),
    "05_alex60_fenrir40": ({"em_alex": 0.6, "am_fenrir": 0.4}, 0.92, True),
    "06_alex60_santa40": ({"em_alex": 0.6, "em_santa": 0.4}, 0.92, True),
    "07_alex70_george30": ({"em_alex": 0.7, "bm_george": 0.3}, 0.92, True),
    "08_santa_calida": ({"em_santa": 1.0}, 0.92, True),
}


def main() -> int:
    from faster_whisper import WhisperModel
    from kokoro_onnx import Kokoro

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    k = Kokoro(str(ROOT / "library/voices/kokoro/kokoro-v1.0.onnx"), str(ROOT / "library/voices/kokoro/voices-v1.0.bin"))
    asr = WhisperModel("small", device="cpu", compute_type="int8")
    ref = words(TEXTO)
    rows = []
    for name, (mix, speed, warm) in VARIANTS.items():
        t0 = time.perf_counter()
        samples, sr = k.create(TEXTO, voice=blend_style(k, mix), speed=speed, lang="es")
        raw = OUT / f"{name}_raw.wav"
        sf.write(raw, samples, sr)
        final = OUT / f"{name}.wav"
        chain = (WARM_CHAIN + "," if warm else "") + "loudnorm=I=-16:TP=-1.5:LRA=11"
        run_ffmpeg(["-i", raw, "-af", chain, "-ar", 48000, "-ac", 1, final])
        raw.unlink()
        seg, _ = asr.transcribe(load_audio(final), language="es", beam_size=5)
        hyp = " ".join(s.text for s in seg)
        score = wer(ref, words(hyp))
        rows.append((name, mix, speed, warm, score, hyp.strip()))
        print(f"{name:22} WER {score:5.1%}  ({time.perf_counter() - t0:4.1f}s)")
    lines = ["# Variantes de voz cálida", "", f"Texto: {TEXTO}", "",
             "| Archivo | Mezcla | Vel. | Cálida | WER | Transcripción |", "|---|---|---|---|---|---|"]
    lines += [f"| {n}.wav | {m} | {s} | {'sí' if w else 'no'} | {e:.1%} | {h} |" for n, m, s, w, e, h in rows]
    (OUT / "informe.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
