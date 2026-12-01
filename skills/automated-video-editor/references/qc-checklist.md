# Control de calidad técnico del archivo final

| Comprobación | Herramienta | Criterio |
|---|---|---|
| Resolución y fps | ffprobe | 1920×1080, 30 fps constantes |
| Códecs | ffprobe | h264 (High) + aac, 48 kHz |
| Duración | ffprobe | = suma de los segmentos ± 0,5 s; dentro de `target_minutes` o justificada |
| Sonoridad | loudnorm (medición) | −14 ± 1 LUFS, TP ≤ −1 dBTP |
| Negros inesperados | blackdetect | Solo donde hay `dip_to_black` |
| Silencios largos | silencedetect (−50 dB, 2 s) | Ninguno sin intención |
| Fotogramas de muestra | 1 cada 30 s → `build/qc/` | Revisión visual: legibilidad de rótulos, sin deformaciones, sin marcas de agua ajenas |
| Subtítulos | parser SRT | Sin solapamientos; ≤42 caracteres por línea; termina antes del final |
| Tamaño | — | Orientativo: 1–2 GB para 12 min a CRF 19 (YouTube recodifica de todas formas) |

El resultado va a `reports/qc.md`. **No declares un vídeo terminado sin este informe.**
