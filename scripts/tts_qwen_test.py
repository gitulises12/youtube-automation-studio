"""Prueba de Qwen3-TTS 0.6B (Apache-2.0) en CPU. Ejecutar con .venv-qwen.

Uso:  .venv-qwen/Scripts/python scripts/tts_qwen_test.py [clone|custom|all]
Salida: exports/voice-natural/qwen_*.wav
"""
import sys
import time
from pathlib import Path

import soundfile as sf
import torch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "exports" / "voice-natural"
REF = ROOT / "library" / "voices" / "reference" / "kokoro_em_alex_ref.wav"
REF_TEXT = (ROOT / "library" / "voices" / "reference" / "kokoro_em_alex_ref.txt").read_text(encoding="utf-8")
TEXTO = ("El siete de noviembre de mil novecientos cuarenta, un puente de acero empezó a retorcerse como si "
         "fuera de goma. No había tormenta. Y sin embargo, en menos de una hora, ochocientos cincuenta y tres "
         "metros de ingeniería moderna terminaron en el fondo del estrecho. Lo más inquietante es que alguien "
         "ya lo había advertido.")


def timed(label, fn):
    t0 = time.perf_counter()
    wavs, sr = fn()
    el = time.perf_counter() - t0
    wav = wavs[0] if isinstance(wavs, (list, tuple)) else wavs
    dur = len(wav) / sr
    sf.write(OUT / f"{label}.wav", wav, sr)
    print(f"{label:28} audio {dur:5.1f}s · generado en {el:6.1f}s · {dur / el:.2f}x tiempo real", flush=True)


def main():
    from qwen_tts import Qwen3TTSModel
    OUT.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(8)
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("clone", "all"):
        t0 = time.perf_counter()
        m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-Base", device_map="cpu", dtype=torch.float32)
        print(f"Base cargado en {time.perf_counter() - t0:.0f}s · idiomas: {m.get_supported_languages()}", flush=True)
        timed("qwen_clon_kokoro", lambda: m.generate_voice_clone(text=TEXTO, language="Spanish",
                                                                 ref_audio=str(REF), ref_text=REF_TEXT))
        del m
    if mode in ("custom", "all"):
        t0 = time.perf_counter()
        m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", device_map="cpu",
                                          dtype=torch.float32)
        speakers = m.get_supported_speakers()
        print(f"CustomVoice cargado en {time.perf_counter() - t0:.0f}s · voces: {speakers}", flush=True)
        for spk in (sys.argv[2].split(",") if len(sys.argv) > 2 else speakers[:3]):
            timed(f"qwen_voz_{spk}", lambda spk=spk: m.generate_custom_voice(text=TEXTO, language="Spanish", speaker=spk))
    return 0


if __name__ == "__main__":
    sys.exit(main())
