"""Prueba de Chatterbox Multilingual (MIT) en CPU. Ejecutar con .venv-chatterbox.

Uso:  .venv-chatterbox/Scripts/python scripts/tts_chatterbox_test.py
Salida: exports/voice-natural/chatterbox_*.wav
"""
import sys
import time
from pathlib import Path

import torch
import torchaudio

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "exports" / "voice-natural"
REF = ROOT / "library" / "voices" / "reference" / "kokoro_em_alex_ref.wav"
TEXTO = ("El siete de noviembre de mil novecientos cuarenta, un puente de acero empezó a retorcerse como si "
         "fuera de goma. No había tormenta. Y sin embargo, en menos de una hora, ochocientos cincuenta y tres "
         "metros de ingeniería moderna terminaron en el fondo del estrecho. Lo más inquietante es que alguien "
         "ya lo había advertido.")
VARIANTS = {  # nombre: (exaggeration, cfg_weight)
    "chatterbox_neutra": (0.5, 0.5),
    "chatterbox_narrador": (0.4, 0.35),   # más pausada y sobria
    "chatterbox_expresiva": (0.7, 0.4),
}


def main():
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    OUT.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(8)
    t0 = time.perf_counter()
    model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    print(f"modelo cargado en {time.perf_counter() - t0:.0f}s")
    for name, (exa, cfg) in VARIANTS.items():
        t0 = time.perf_counter()
        wav = model.generate(TEXTO, language_id="es", audio_prompt_path=str(REF), exaggeration=exa, cfg_weight=cfg)
        el = time.perf_counter() - t0
        dur = wav.shape[-1] / model.sr
        torchaudio.save(str(OUT / f"{name}.wav"), wav, model.sr)
        print(f"{name:22} audio {dur:5.1f}s · generado en {el:5.1f}s · {dur / el:.2f}x tiempo real")
    return 0


if __name__ == "__main__":
    sys.exit(main())
