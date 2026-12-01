"""Trabajador de TTS neuronal (Qwen3-TTS o Chatterbox) que se ejecuta en SU propio entorno virtual.

Lo lanza studio/voice.py:
  .venv-qwen/Scripts/python studio/tts_worker.py qwen <jobs.json>
  .venv-chatterbox/Scripts/python studio/tts_worker.py chatterbox <jobs.json>

jobs.json = {"ref_audio": "...", "ref_text": "...", "lang": "es", "options": {...},
             "items": [{"id": "S01", "text": "...", "out": "C:/.../S01.wav"}, ...]}
Carga el modelo UNA vez, genera cada segmento y lo guarda al terminar. Si el archivo de salida ya existe,
lo salta: una generación larga interrumpida se puede reanudar sin repetir trabajo.
Solo depende de torch/soundfile y del paquete del motor (no importa nada del estudio).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path


def main() -> int:
    engine, jobs_path = sys.argv[1], Path(sys.argv[2])
    jobs = json.loads(jobs_path.read_text(encoding="utf-8"))
    pending = [it for it in jobs["items"] if not Path(it["out"]).exists()]
    print(f"[{engine}] {len(jobs['items']) - len(pending)} ya generados, {len(pending)} pendientes", flush=True)
    if not pending:
        return 0
    import soundfile as sf
    import torch
    torch.set_num_threads(int(jobs.get("options", {}).get("threads", 8)))
    opts = jobs.get("options", {})
    t0 = time.perf_counter()
    if engine == "qwen":
        from qwen_tts import Qwen3TTSModel
        model = Qwen3TTSModel.from_pretrained(opts.get("model", "Qwen/Qwen3-TTS-12Hz-0.6B-Base"),
                                              device_map="cpu", dtype=torch.float32)
        prompt = model.create_voice_clone_prompt(ref_audio=jobs["ref_audio"], ref_text=jobs["ref_text"])

        def synth(text):
            wavs, sr = model.generate_voice_clone(text=text, language="Spanish", voice_clone_prompt=prompt)
            return wavs[0], sr
    elif engine == "chatterbox":
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")

        def synth(text):
            wav = model.generate(text, language_id=jobs.get("lang", "es"), audio_prompt_path=jobs["ref_audio"],
                                 exaggeration=float(opts.get("exaggeration", 0.5)),
                                 cfg_weight=float(opts.get("cfg_weight", 0.5)))
            return wav.squeeze(0).numpy(), model.sr
    else:
        raise SystemExit(f"motor desconocido: {engine}")
    print(f"[{engine}] modelo cargado en {time.perf_counter() - t0:.0f}s", flush=True)
    for i, it in enumerate(pending, 1):
        t1 = time.perf_counter()
        audio, sr = synth(it["text"])
        out = Path(it["out"])
        tmp = out.with_suffix(".part.wav")
        sf.write(tmp, audio, sr)
        tmp.replace(out)  # escritura atómica: nunca queda un archivo a medias con el nombre final
        dur = len(audio) / sr
        el = time.perf_counter() - t1
        print(f"[{engine}] {i}/{len(pending)} {it['id']}: {dur:5.1f}s de audio en {el:5.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
