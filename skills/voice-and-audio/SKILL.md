---
name: voice-and-audio
description: "Producción de narración y audio para documentales de YouTube. Prepara el texto para que la voz sintética lo pronuncie bien, genera la voz por segmento con TTS local (Kokoro o Piper) o integra la grabación de una persona, y monta música, efectos y mezcla final normalizada para YouTube. Úsala para generar la voz o la locución, cambiar la voz, arreglar pronunciaciones, elegir o mezclar música y efectos, o resolver problemas de volumen o sonoridad (etapas 8 y 9)."
compatibility: "Requiere el motor local de youtube-automation-studio (.venv con kokoro-onnx/piper-tts y FFmpeg). Sin él, solo sirve la preparación del texto (scripts/speakable.py)."
---

# Voice and Audio

El audio pesa más en la retención que la imagen: un espectador tolera una imagen mediocre, pero no una voz que cansa ni una música que tapa la narración.

## Etapa 8 — Narración

1. **Prepara el texto:** `python scripts/speakable.py --project <proyecto>` genera `build/narration_tts.json` con cifras, horas, unidades y porcentajes escritos como se pronuncian. **No modifica `storyboard.json`**: el guion sigue siendo legible y los subtítulos usan la versión escrita.
2. **Revisa los avisos** del script: el género de "un/una" ante sustantivos femeninos ("veintiuna personas") y las siglas. Corrige en `narration_tts.json`. Si una sigla se pronuncia como palabra (NASA) déjala; si se deletrea, escríbela como suena.
3. **Genera la voz** con el motor: `.venv/Scripts/python -m studio voice <proyecto>` (`--only S03` para regenerar un segmento; `--refresh-text` si cambió la narración). Se crea un WAV por segmento en `audio/voice/S01.wav`… Usa la voz de `project.json → voice` (por defecto, Kokoro `em_alex` a velocidad 0.95).
4. **Comprueba:** la duración real de cada WAV frente a `est_seconds` (si la diferencia supera el 30 %, revisa el texto) y el informe de inteligibilidad (`scripts/voice_intelligibility.py` del estudio; un WER por encima del 8 % en un segmento indica un problema de pronunciación).
5. **Voz humana:** si `voice.engine = human`, el usuario graba cada segmento con el nombre del ID (`S01.wav`). Sigue la guía de grabación de `references/audio-pipeline.md`.

## Modalidad dinámica
Con `mode = dinamico`, el motor aplica automáticamente una voz un 6 % más rápida con más presencia (`ENERGY_CHAIN`) y pausas un 40 % más cortas. Los efectos de sonido (`audio.sfx`) salen de `library/sfx/` (propios, generados con `scripts/make_sfx.py`), y la música `playful` es la pista alegre.

## Etapa 9 — Música, efectos y mezcla

1. **Música:** una pista por bloque narrativo según `audio.music`. Fuentes y licencias en `references/music-sources.md`. Registra **cada pista** en `registers.json → assets` igual que una imagen.
2. **Mezcla** (motor: `.venv/Scripts/python -m studio audio <proyecto>`), objetivos en `references/audio-pipeline.md`:
   - voz siempre por encima: música −18 a −22 dB bajo la voz, con ducking automático (sidechain);
   - SFX puntuales, nunca encima de una frase clave;
   - salida normalizada a **−14 LUFS integrados, True Peak ≤ −1 dBTP** (referencia de reproducción de YouTube).
3. **Verifica midiendo**, no suponiendo: el motor imprime los LUFS reales con `ffmpeg loudnorm`. Anota el valor en el informe.

## Licencias de voz

| Voz | Licencia | Atribución |
|---|---|---|
| Kokoro (todas) | Apache-2.0 | No obligatoria |
| Piper es_MX-claude-high | Apache-2.0 | No obligatoria |
| Piper es_ES-davefx-medium | CC0 | No |
| Piper es_MX-ald-medium | Unlicense | No |
| Piper es_AR-daniela-high | CC BY-SA 4.0 | **Sí**, en la descripción |

Una voz sintética no obliga a declarar contenido sintético en YouTube. Lo que no está permitido es **clonar la voz de una persona real** sin su permiso, y este sistema no lo hace.

## Referencias

- `references/audio-pipeline.md`: niveles, filtros y grabación humana.
- `references/music-sources.md`: dónde conseguir música y efectos legales y gratuitos.
