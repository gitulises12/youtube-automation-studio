---
name: automated-video-editor
description: "Montaje automatizado de documentales con FFmpeg a partir de storyboard.json, y generación de subtítulos sincronizados. Une voz, imágenes con movimiento (Ken Burns), vídeo de archivo, gráficos, rótulos, música y transiciones, y exporta en 1080p para YouTube. Úsala para montar, renderizar o exportar el vídeo, generar o corregir subtítulos (SRT/VTT), resolver errores de FFmpeg, ajustar ritmo, transiciones o sincronía, o revisar la calidad técnica del archivo final (etapas 10 y 11)."
compatibility: "Requiere FFmpeg 6+ y el motor local de youtube-automation-studio (.venv con faster-whisper). En este equipo, codificación por hardware Intel QSV verificada (h264_qsv)."
---

# Automated Video Editor

El montaje es determinista: el mismo `storyboard.json` con los mismos recursos produce siempre el mismo vídeo. No se edita "a mano" el resultado; si algo está mal, se corrige el storyboard o el motor y se vuelve a renderizar.

## Requisitos previos

- `approvals.script` aprobado.
- El validador del production-manager sin errores.
- `audio/voice/S*.wav` para todos los segmentos y la mezcla de la etapa 9.

## Etapa 10 — Montaje

1. **Tiempos reales:** la duración de cada segmento la marca su WAV de voz más el silencio posterior, no `est_seconds`. El motor calcula la línea de tiempo a partir de las duraciones reales.
2. **Renderiza por segmentos** (`.venv/Scripts/python -m studio edit <proyecto>` (añade `--qsv` para una exportación rápida)): cada segmento se genera como un clip en `build/` y luego se concatenan. Así, si falla uno, solo se repite ese.
3. **Recetas FFmpeg** en `references/ffmpeg-recipes.md`: Ken Burns con `zoompan`, rótulos con `drawtext` y las fuentes del canal, transiciones con `xfade`, ajuste del vídeo de archivo a 16:9 sin deformar.
4. **Exportación:** H.264 High, 1920×1080, 30 fps, yuv420p, CRF 18–20 (libx264) o `global_quality` 20–22 (h264_qsv); AAC 320 kbps a 48 kHz; `-movflags +faststart`. Usa QSV para las pruebas rápidas y libx264 `slow` para el máster final si hay tiempo.
5. **Control de calidad automático** (`references/qc-checklist.md`), con ffprobe: duración, resolución, fps, códecs, LUFS y fotogramas negros inesperados (`blackdetect`). Extrae un fotograma cada 30 s a `build/qc/` y **revísalos como imagen**: Claude puede ver fotogramas, aunque no reproducir el vídeo.

## Etapa 11 — Subtítulos

1. **El texto sale del guion, no de una transcripción**: así no hay errores de reconocimiento.
2. **Los tiempos** se obtienen alineando el guion con el audio: faster-whisper (modelo `small`, int8, CPU) con marcas por palabra sobre cada `S*.wav`, y luego cada palabra del guion se asigna a la marca más cercana. Decodifica el audio con FFmpeg, no con PyAV: la versión de `av` instalada es incompatible con faster-whisper 1.2.1 (verificado).
3. **Reglas de formato:** máximo 2 líneas de 42 caracteres; entre 1 y 7 s por subtítulo; no partir entre artículo y sustantivo; los números como en el guion (cifras, no palabras).
4. Genera `subtitles/es.srt` y `es.vtt`. **No se queman en el vídeo**: se suben como pista para que YouTube los indexe y el espectador pueda desactivarlos.
5. Comprueba: ningún subtítulo se solapa con otro y el último termina antes del final del vídeo.

## Si algo falla

- **FFmpeg no está en PATH:** el motor lo localiza con `check_environment.find_tool()`, que busca en la carpeta de paquetes de winget.
- **Memoria (8 GB):** no transcribas y renderices a la vez; renderiza por segmentos.
- **Vídeo de archivo en .ogv o .webm:** conviértelo primero a un intermedio (`-c:v libx264 -crf 16`) para que el montaje sea estable.

## Referencias

- `references/ffmpeg-recipes.md`: comandos probados.
- `references/qc-checklist.md`: control de calidad técnico.
