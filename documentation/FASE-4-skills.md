# FASE 4 — Construcción de Skills

Fecha: 2026-11-30 · Estado: completada (con pruebas de comportamiento pendientes; ver §4)

## 1. Qué se construyó

10 Skills en `skills/`, instaladas en `~/.claude/skills/` y empaquetadas en `exports/skills-zip/` (un ZIP por Skill, más un paquete con todas).

| Skill | Scripts (solo biblioteca estándar) | Referencias |
|---|---|---|
| production-manager | `validate.py`, `new_project.py`, `approve.py`, `status.py` | esquemas de datos, plantilla de entrega |
| youtube-research | — | ficha de temas, brief, guía de fuentes |
| documentary-fact-checker | — | plantilla de verificación |
| documentary-scriptwriter | `script_tools.py` (render / check) | estructura, estilo de voz, lista de retención |
| cinematic-storyboard | `commons_assets.py` (buscar, descargar y registrar con licencia real) | guía visual, especificación de gráficos, guía de prompts |
| voice-and-audio | `speakable.py` (texto → pronunciable) | cadena de audio, fuentes de música |
| automated-video-editor | — (el motor llega en la Fase 5) | recetas FFmpeg, control de calidad |
| thumbnail-and-packaging | — | especificación de miniatura, títulos, descripción |
| youtube-compliance | `license_audit.py` | lista de verificación de políticas (19 puntos, con fuentes) |
| youtube-analytics | `analyze.py` | métricas, árbol de diagnóstico, plantilla de informe |

Otros archivos: `config/channel.yaml`, `scripts/install_skills.py`, `scripts/voice_intelligibility.py`, `README.md`.

## 2. Pruebas ejecutadas (reales)

| Prueba | Resultado |
|---|---|
| `quick_validate.py` (skill-creator) en las 10 Skills | ✅ 10/10 válidas, tras corregir el fallo de YAML (§3) |
| `validate.py` con 11 errores sembrados (licencia NC, afirmación sin verificar, ID duplicado, recurso sin registro, etapa sin aprobación…) | ✅ detecta los 11, más 5 avisos correctos |
| `validate.py` con un archivo en cp1252 | ✅ informa del error (antes se caía; corregido) |
| `approve.py`: aprobar la publicación sin entrega aprobada | ✅ bloqueado |
| `approve.py`: rechazo con `--back 4` | ✅ el proyecto vuelve a la etapa 4 |
| `script_tools.py check` con 10 problemas sembrados | ✅ detecta los 10 |
| `script_tools.py render` | ✅ guion legible con tiempos acumulados |
| `commons_assets.py` contra la API real de Commons (caso Tacoma 1940) | ✅ descarga un vídeo de dominio público, registra autor y licencia, evita duplicados y **rechaza** una licencia que no reconoce con certeza |
| `speakable.py`: 28 conversiones número → palabras | ✅ 28/28 ("veintiún mil", "ciento un mil", "un millón uno"…) |
| `license_audit.py` con 7 casos sembrados | ✅ 3 errores, 3 avisos y el bloque de créditos correcto |
| `analyze.py` con 5 vídeos sintéticos | ✅ 5 diagnósticos correctos (promesa rota, CTR bajo, pocas impresiones, destacado, normal) |
| Prueba de inteligibilidad de voces (Whisper small) | ✅ Kokoro ×3 y Piper davefx: 0 errores efectivos |

## 3. Problemas encontrados y corregidos

1. **YAML inválido en 3 Skills:** las descripciones contenían ": ", lo que rompe la cabecera, y esas Skills no habrían cargado. Ahora todas las descripciones van entre comillas.
2. **faster-whisper 1.2.1 es incompatible con la versión instalada de PyAV** (`metadata_errors`). Solución: decodificar el audio con FFmpeg, que es más robusto y además no depende de PyAV.
3. **El validador se caía** con archivos que no estaban en UTF-8. Ahora informa del error.
4. Corregidos dos ejemplos imprecisos dentro de las propias Skills (Tacoma y una cifra del Challenger) para no enseñar datos sin verificar.

## 4. Pendiente y limitaciones

- **Pruebas de comportamiento de las Skills** (que se activen solas ante peticiones reales y que el resultado sea bueno): `skill-creator` propone evals con subagentes. Las haré en la **Fase 7** con el proyecto piloto, que es una prueba más realista que prompts sintéticos.
- **Las Skills de producción** (`voice-and-audio`, `automated-video-editor`, la parte de miniatura de `thumbnail-and-packaging`) describen comandos `python -m studio.*` que **todavía no existen**: son el motor de la Fase 5.
- Las recetas FFmpeg de Ken Burns, rótulos y transiciones no están verificadas todavía (marcadas en el archivo); solo está verificada la codificación.
- La decodificación de `.ogv` (vídeo de archivo de Commons) no está probada en el montaje.

## 5. Decisiones tomadas por delegación

Nicho, nombre provisional y voz provisional: ver `FASE-3-arquitectura.md`. Todo es reversible desde `config/channel.yaml`.
