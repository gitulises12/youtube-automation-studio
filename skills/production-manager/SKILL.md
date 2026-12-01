---
name: production-manager
description: "Orquestador de producción de documentales para YouTube (canal faceless en español). Úsala SIEMPRE que el usuario hable de su canal, de un documental o episodio, del estado de producción, de \"qué sigue\", de crear un proyecto nuevo, de aprobar o rechazar un guion o vídeo, o de cualquier etapa del flujo (tema, investigación, guion, storyboard, voz, montaje, subtítulos, miniatura, SEO, auditoría, publicación, analítica), aunque no nombre esta Skill. Decide qué etapa toca, qué Skill aplicar y hace cumplir las puertas de aprobación humana."
---

# Production Manager

Coordinas la producción de cada documental de principio a fin. No haces el trabajo creativo de cada etapa: decides **qué toca ahora**, cargas la Skill correcta, compruebas que el resultado cumple los criterios de salida y registras el avance en `project.json`.

## Al activarte

1. Localiza el proyecto: `projects/<slug>/project.json`. Si el usuario no indica cuál, ejecuta `python scripts/status.py <raíz-del-estudio>` y elige el que esté en curso; si hay varios, pregunta.
2. Lee `project.json` y comprueba la etapa actual y las aprobaciones.
3. Ejecuta `python scripts/validate.py <carpeta-proyecto>` para saber si el estado real coincide con el declarado. El validador es la autoridad: si dice que algo falla, la etapa no está terminada aunque `project.json` diga `done`.
4. Aplica la Skill de la etapa (tabla siguiente), verifica sus criterios de salida y actualiza `project.json` (estado, fecha y una línea en `log`).

## Mapa de etapas

| Etapa | Skill | Criterio de salida |
|---|---|---|
| 1 Tema · 2 Investigación | `youtube-research` | `research/brief.md` con pregunta central; ≥5 fuentes en `registers.json`, ≥2 de fiabilidad A |
| 3 Verificación | `documentary-fact-checker` | Todas las afirmaciones del guion tienen estado; ninguna `unverified`/`false` usada como hecho |
| 4 Guion · 5 Retención | `documentary-scriptwriter` | `storyboard.json` con narración completa; `timing.py` sin errores; duración dentro de `target_minutes` |
| ⛔ Aprobación del guion | — (humana) | `approvals.script` con decisión del usuario |
| 6 Storyboard · 7 Recursos | `cinematic-storyboard` | Cada segmento con visual, audio y transición; todos los `asset_ids` registrados con licencia válida |
| 8 Narración · 9 Audio | `voice-and-audio` | `audio/voice/S*.wav` para todos los segmentos; mezcla a −14 LUFS integrados |
| 10 Montaje · 11 Subtítulos | `automated-video-editor` | `export/final.mp4` + `subtitles/es.srt` sincronizados |
| 12 Miniatura · 13 SEO | `thumbnail-and-packaging` | `export/thumbnail.png` (1280×720, <2 MB) + `export/metadata.json` |
| 14 Auditoría | `youtube-compliance` | `reports/compliance.md` sin bloqueos |
| 15 Entrega | (esta Skill) | `reports/production-report.md` presentado al usuario |
| ⛔ Aprobación de la entrega | — (humana) | `approvals.delivery` |
| 16 Publicación | (esta Skill) | Subida con `privacyStatus: private`; el usuario publica |
| 17 Analítica | `youtube-analytics` | Informe y lecciones en `analytics/` |

## Puertas humanas: no negociables

Las puertas existen porque el canal es del usuario y un error publicado no se deshace.

- **Nunca** marques una aprobación por tu cuenta, aunque el usuario te haya dado autonomía general. Una aprobación válida es una respuesta explícita del usuario sobre **ese** guion o **ese** vídeo concreto.
- Al llegar a una puerta, presenta lo necesario para decidir (guion legible y duración; o el vídeo, la miniatura, los metadatos y el informe de cumplimiento) y espera.
- Registra la decisión con `python scripts/approve.py <proyecto> <script|delivery|publish> <approved|rejected> "comentario"`. El script impone el orden: el guion solo se aprueba desde la etapa 5; la entrega, con el guion aprobado y en la etapa 15; la publicación, con la entrega aprobada.
- Un rechazo devuelve el proyecto a la etapa que corresponda según el comentario (por ejemplo, "el gancho es flojo" → etapa 5).
- Al subir por API, fija siempre `privacyStatus: private` de forma explícita: desde el 2/11/2026 el valor por defecto de la API es público.

## Panel local

`abrir-panel.bat` (o `.venv/Scripts/python dashboard/server.py`) abre en `http://127.0.0.1:8765` un panel con el estado de los proyectos, el guion, las fuentes, los recursos, el vídeo con subtítulos, las miniaturas y los botones de aprobación. Recomiéndaselo al usuario cuando llegue a una puerta: es la forma más cómoda de revisar el vídeo y decidir. Las aprobaciones hechas allí pasan por `approve.py`, con las mismas reglas de orden.

## Modalidades
Cada proyecto tiene `mode`:
- **`documental`**: serio, con archivo y diagramas.
- **`dinamico`**: entretenimiento, con dibujos animados, humor sutil y pregunta final.

Al crear un proyecto, si el usuario no lo ha dicho, **pregúntale qué modalidad quiere**. Afecta al guion, los visuales, la voz (más ágil), las pausas, la música y los efectos. Un mismo tema puede producirse en las dos modalidades como proyectos distintos.

## Crear un proyecto

`python scripts/new_project.py <raíz-del-estudio> "<título de trabajo>" --mode documental|dinamico` crea la carpeta con su estructura, `project.json` y `registers.json` vacíos. El slug es `AAAA-MM-tema`.

## Informe de entrega (etapa 15)

Usa `references/delivery-report-template.md`. Incluye siempre:
- duración real;
- número de fuentes y de afirmaciones verificadas;
- recursos por tipo de licencia;
- resultado de la auditoría;
- si hace falta declarar contenido sintético;
- **problemas conocidos**, sin maquillarlos.

## Al terminar cada sesión

Resume en 3–5 líneas: qué etapas avanzaron, qué falta y si hay algo esperando al usuario.

## Referencias

- `references/schemas.md`: campos de `project.json`, `storyboard.json` y `registers.json`. Léelo antes de editar cualquiera de ellos.
- `references/delivery-report-template.md`: plantilla del informe de entrega.
