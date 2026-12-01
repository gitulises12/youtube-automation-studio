# FASE 3 — Arquitectura del sistema

Fecha: 2026-11-30 · Estado: completada

## Decisiones tomadas (delegadas por el usuario el 2026-11-30)

| Decisión | Elección | Motivo | Reversible |
|---|---|---|---|
| Nicho | Desastres e ingeniería, enfoque forense | Mejor puntuación (28/30); sin competencia en español; abundante material de dominio público | Sí: las Skills son agnósticas al nicho y el nicho se configura en `config/channel.yaml` |
| Marca provisional | **CAUSA RAÍZ** | Ver FASE 2 §4 | Pendiente de comprobar el @handle al crear el canal |
| Voz provisional | Kokoro `em_alex` (respaldo: `em_santa`) | WER 0 % efectivo (el 4,4 % medido se debe solo a "1911" en cifras), Apache‑2.0, timbre masculino sobrio | Sí: es un campo de `project.json`; la confirmación final es de oído |
| Skills | 10 consolidadas (FASE 1 §3) | Evitar solapamientos y activaciones dobles | — |

## Principios

1. **Una sola fuente de verdad por proyecto.** `storyboard.json` contiene la narración, los tiempos, los visuales, el audio y las fuentes de cada segmento. El guion legible (`script.md`), los subtítulos, la voz y el montaje **se derivan** de ese archivo; nunca se editan por separado.
2. **Lo creativo lo hace Claude con las Skills; lo mecánico, Python.** La investigación, el guion y el storyboard requieren juicio. La voz, el montaje, los subtítulos y la exportación son deterministas y reproducibles.
3. **Puertas humanas obligatorias:** la aprobación del guion (tras la etapa 5), la de la entrega (etapa 15) y la de la publicación (etapa 16). El sistema **nunca** las salta.
4. **Trazabilidad:** cada afirmación del guion apunta a una fuente (`claim_ids → source_ids`). Cada recurso visual o sonoro tiene un registro de licencia (`assets`). Sin registro, no entra en el montaje.
5. **Cada proyecto es autocontenido:** la carpeta `projects/<slug>/` se puede archivar o mover y sigue siendo comprensible.

## Estructura de un proyecto

```
projects/2027-01-armero-1985/
├── project.json          estado, etapas, aprobaciones, voz
├── registers.json        fuentes (F..), afirmaciones (C..), recursos (A..)
├── research/
│   ├── brief.md          ángulo, pregunta central, público
│   └── notes.md          notas de investigación con citas
├── script/
│   ├── script.md         guion legible (generado desde storyboard.json)
│   └── factcheck.md      informe de verificación
├── storyboard.json       FUENTE DE VERDAD
├── assets/{images,video,graphics}/
├── audio/{voice,music,sfx}/   voz por segmento: S01.wav, S02.wav…
├── subtitles/            es.srt, es.vtt
├── build/                intermedios (se pueden borrar)
├── export/               final.mp4, thumbnail.png, metadata.json
└── reports/              compliance.md, production-report.md
```

## Ciclo de vida: etapas → Skills → scripts

| Etapa | Qué produce | Skill | Script del motor (Fase 5) |
|---|---|---|---|
| 1 Tema | `research/brief.md` | `youtube-research` | `new_project.py` |
| 2 Investigación | `notes.md`, `registers.sources` | `youtube-research` (+ `deep-research` oficial) | — |
| 3 Verificación | `registers.claims`, `factcheck.md` | `documentary-fact-checker` | `validate.py --claims` |
| 4 Guion | `storyboard.json` (narración) | `documentary-scriptwriter` | `render_script.py` → `script.md` |
| 5 Retención | `storyboard.json` revisado | `documentary-scriptwriter` | `validate.py --timing` |
| ⛔ | **Aprobación del guion** | `production-manager` | `approve.py script` |
| 6 Storyboard | visuales, audio, transiciones | `cinematic-storyboard` | `validate.py --storyboard` |
| 7 Recursos | `assets/`, `registers.assets` | `cinematic-storyboard` | `fetch_assets.py`, `make_graphics.py` |
| 8 Narración | `audio/voice/S*.wav` | `voice-and-audio` | `make_voice.py` |
| 9 Audio | mezcla con música y SFX | `voice-and-audio` | `mix_audio.py` |
| 10 Montaje | `build/` → `export/final.mp4` | `automated-video-editor` | `render_video.py` |
| 11 Subtítulos | `subtitles/es.srt` | `automated-video-editor` | `make_subtitles.py` |
| 12 Miniatura y títulos | `export/thumbnail.png` | `thumbnail-and-packaging` (+ `canvas-design`) | `make_thumbnail.py` |
| 13 SEO | `export/metadata.json` | `thumbnail-and-packaging` | — |
| 14 Auditoría | `reports/compliance.md` | `youtube-compliance` | `audit.py` |
| 15 Entrega | `reports/production-report.md` | `production-manager` | `report.py` |
| ⛔ | **Aprobación de la entrega** | `production-manager` | `approve.py delivery` |
| 16 Publicación | subida **privada** por API | `production-manager` | `upload.py` (Fase 10) |
| 17 Analítica | `analytics/` | `youtube-analytics` | `fetch_analytics.py` (Fase 10) |

## Estados de etapa

`pending → in_progress → done` · `blocked` (con motivo en `log`) · las puertas pasan a `approved` o `rejected` (con comentario). Un rechazo devuelve el proyecto a la etapa indicada.

## Reglas de validación (las aplicará `validate.py`)

- Cada segmento tiene `narration`, `est_seconds` (estimado a unas 150 palabras por minuto), `visual.type`, `transition_out` y, si contiene datos, `claim_ids`.
- Toda afirmación referenciada existe y su estado es `verified`. Las `partially` exigen una formulación prudente y las `unverified`/`false` bloquean.
- Todo `asset_id` existe en `registers.assets` y tiene una licencia permitida: `PD*`, `CC0`, `CC-BY*`, `CC-BY-SA*` (con aviso), `Pexels`, `Pixabay`, `own` o `generated`. **Prohibidas: `NC`, `ND` y licencia desconocida.**
- `realistic_synthetic: true` en cualquier recurso activa la obligación de declarar contenido alterado o sintético en YouTube Studio.
- La duración total debe estar dentro de `target_minutes`. Si sobra contenido se recorta; nunca se rellena.

## Instalación de las Skills

- El código fuente vive en `skills/` (versionado con el proyecto).
- `scripts/install_skills.py` las copia a `~/.claude/skills/` para Claude Code y genera `exports/skills-zip/*.zip` para subirlas a claude.ai.
- Las Skills creativas funcionan también en claude.ai. Las de producción (`voice-and-audio`, `automated-video-editor`) necesitan el motor local.
