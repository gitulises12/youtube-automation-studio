# FASE 5 — Motor local de producción

Fecha: 2026-11-30 · Estado: completada y verificada con un proyecto de prueba de punta a punta

## 1. Qué se construyó

Paquete `studio/`, que se usa con `.venv/Scripts/python -m studio <comando> <proyecto>`:

| Módulo | Etapa | Qué hace |
|---|---|---|
| `voice.py` | 8 | Narración por segmento con Kokoro o Piper (o limpieza de la voz humana), con el texto preparado por `speakable`; normaliza a −16 LUFS y recorta silencios |
| `audio.py` | 9 | Pista de voz con pausas exactas (precisión de muestra), música por bloques con ducking, mezcla en 2 pasadas a −14 LUFS. Registra cada pista de música en `registers.json` para los créditos |
| `graphics.py` | 6–7 | 8 generadores animados con la marca: `title_card`, `data_card`, `countdown`, `timeline`, `map_point`, `map_route` (Natural Earth), `chart_bar`, `chart_line`. Rótulos superpuestos (`timestamp`, `label`, `quote`, `data`) |
| `edit.py` | 10 | Clip por segmento (Ken Burns suave con Pillow, vídeo de archivo encuadrado, gráficos, rótulos con fundido, recorte de bordes de escaneo), transiciones (`crossfade`, `dip_to_black`, corte), concatenación y exportación (x264 o QSV). **Se niega a montar sin la aprobación humana del guion** |
| `subtitles.py` | 11 | SRT/VTT con el texto exacto del guion; tiempos con faster-whisper (palabras) y alineación difflib; cortes en la puntuación, ≤42 caracteres por línea, sin terminar en palabra débil |
| `thumbnail.py` | 12 | Miniaturas 1280×720 con la plantilla CAUSA RAÍZ: desaturación, viñeta, degradado de contraste, círculo ámbar, texto, sello de caso, recorte; más una vista previa a 168×94 |
| `qc.py` | 10–11 | 9 comprobaciones técnicas, fotogramas de muestra y `reports/qc.md` |

Recursos añadidos:
- `library/fonts/` (IBM Plex, OFL);
- `library/maps/` (Natural Earth, dominio público);
- `library/music/catalog.json` con una pista de prueba propia.

Utilidades: `scripts/selftest.py` (9 autopruebas en unos 2 s).

## 2. Prueba de integración real

**Proyecto:** `projects/2026-11-prueba-motor-tacoma/`, un mini documental de 44 s sobre el puente de Tacoma, marcado `test: true` y **no publicable**. Sus datos están marcados como "parciales" porque no se verificaron formalmente.

| Etapa | Resultado medido |
|---|---|
| Recursos | 4 archivos de dominio público (película de 1940, 2 fotos HAER de la Library of Congress, foto de la Universidad de Washington) descargados y registrados con `commons_assets.py` |
| Validación | 0 errores (5 avisos esperados por los datos parciales) |
| Voz (Kokoro em_alex) | 6 segmentos, 40 s de audio generados en 29 s |
| Mezcla | −14,5 LUFS · TP −4,0 dBTP |
| Montaje | 43,72 s reales frente a 43,72 s esperados (los fundidos no desincronizan); 132 s de render |
| Subtítulos | 13 subtítulos, 94 % de las palabras ancladas al audio, sin solapes ni líneas largas |
| Miniaturas | 2 variantes, unos 700 KB cada una, legibles a 168×94 (revisado visualmente) |
| Control de calidad | 9/9 comprobaciones OK |
| Revisión visual | 8 fotogramas del vídeo y las miniaturas, revisados como imagen |

## 3. Problemas encontrados por las pruebas y corregidos

1. **"el 1 de julio" se leía "el un de julio".** Ahora se lee "el primero de julio", y "un" no se aplica delante de preposiciones.
2. **Concordancia de género:** "200 personas" se habría leído "doscientos personas". Ahora se usan formas femeninas delante de sustantivos femeninos ("doscientas", "veintiuna"), respetando que "millones" es masculino (15/15 casos).
3. Commons marca los `.ogv` como `application/ogg`, así que los vídeos acababan en `images/`. Ahora el script también mira la extensión.
4. Las fotos HAER no tienen campo de autor; ahora se usa el campo de crédito como respaldo.
5. **Miniaturas poco legibles** sobre fotos claras: se añadió un degradado de contraste.
6. **Bordes de escaneo** en las fotos de archivo: nuevo parámetro `crop`.
7. Los subtítulos cortaban frases ("como si fuera / de goma"); ahora prefieren cortar en la puntuación.
8. El filtro `tremolo` de FFmpeg no admite frecuencias por debajo de 0,1 Hz (música de prueba).

## 4. Limitaciones conocidas

- **Velocidad:** el montaje tarda unas 3 veces la duración del vídeo; un documental de 12 min supondrá unos 35–40 min de render, más unos 10 min de voz y unos 8 min de subtítulos. Es viable para un vídeo semanal.
- **`diagram` (SVG con capas) no está implementado:** no hay rasterizador SVG instalado. Mientras tanto, los diagramas se usan como PNG estáticos.
- **La transición `whip` se trata como corte.** Los efectos de sonido (`audio.sfx`) todavía no se mezclan, porque no hay biblioteca.
- **Música:** solo existe una pista de prueba sintetizada. Hace falta una pequeña biblioteca curada, descargada a mano de la Biblioteca de audio de YouTube (no tiene API).
- **Calidad de voz y montaje:** Claude ve fotogramas pero no escucha ni ve el vídeo en movimiento. La valoración final del ritmo y de la voz es humana.
- **Espacio:** el proyecto de prueba ocupa 124 MB por 44 s; un documental completo ocupará unos 2–3 GB con intermedios (`build/` se puede borrar tras la entrega).

## 5. Pendiente para el usuario

1. **Ver `projects/2026-11-prueba-motor-tacoma/export/final.mp4`** (44 s) y opinar sobre la voz, el ritmo y el estilo visual.
2. Opcional: descargar de 6 a 10 pistas de la Biblioteca de audio de YouTube (ambientales o tensas) para la biblioteca de música.
