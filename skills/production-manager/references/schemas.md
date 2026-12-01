# Esquemas de datos del estudio

Los tres archivos de cada proyecto son JSON en UTF-8. Los ID son estables: no se renumeran al insertar elementos (para insertar entre S03 y S04 usa `S03b`).

## project.json (`schema: project/1`)

| Campo | Tipo | Notas |
|---|---|---|
| `slug` | str | `AAAA-MM-tema` |
| `mode` | str | `documental` (serio) o `dinamico` (entretenimiento con dibujos animados y humor sutil) |
| `title` | str | título de trabajo, no el de YouTube |
| `channel` | str | id del canal, p. ej. `causa-raiz` |
| `target_minutes` | [min, max] | rango orientativo; el contenido manda |
| `voice` | obj | `engine` (`kokoro`/`piper`/`human`), `voice`, `speed`, `lang` |
| `stage` | int | etapa actual (1–17) |
| `stages` | obj | `"n": {name, status, updated}`; status ∈ pending, in_progress, done, blocked |
| `approvals` | obj | `script`, `delivery`, `publish`: `null` o `{decision, date, comment}` |
| `youtube` | obj | `video_id`, `privacy` (siempre `private` al subir), `published_at` |
| `log` | list | `{date, stage, event}`, en orden cronológico |

## storyboard.json (`schema: storyboard/1`)

`segments[]`, cada uno con:

| Campo | Obligatorio | Notas |
|---|---|---|
| `id` | sí | `S01`, `S02`… |
| `part` | sí | gancho, contexto, desarrollo, giro, climax, consecuencias, cierre, pregunta (final de la modalidad dinámica) |
| `narration` | sí | texto **exacto** que se locuta. Números escritos como se pronuncian si son ambiguos |
| `est_seconds` | sí | narración ÷ 2,5 palabras por segundo (≈150 ppm), más las pausas |
| `visual.description` | sí | qué se ve, en una o dos frases |
| `visual.type` | sí | archive_image, archive_video, map, timeline, diagram, chart, title_card, generated_art, ai_image, cartoon, kinetic_text, question_card |
| `visual.asset_ids` | si el tipo usa archivo | ids de `registers.assets` |
| `visual.motion` | no | static, ken_burns_in, ken_burns_out, pan_left, pan_right |
| `visual.overlay` | no | `{text, style}`; style ∈ timestamp, label, quote, data |
| `visual.prompt` | si `ai_image`/`generated_art` | prompt completo, coherente con la guía de estilo |
| `visual.generator` | si `map`/`timeline`/`chart`/`diagram` | `{kind, params}` para el generador por código |
| `audio.music` | no | etiqueta de ambiente (tension_low, investigation, aftermath, resolve…) |
| `audio.music_level` | no | duck (bajo la voz), full, none |
| `audio.sfx` | no | efectos: `"pop"` o `{"tag": "whoosh", "at": 0.0, "gain": -3}` (catálogo: `library/sfx/catalog.json`: pop, whoosh, ding, tick, thud, boing, rumble) |
| `transition_out` | sí | cut, crossfade (fundido), dip_to_black, whip (barrido lateral rápido, modalidad dinámica) |
| `source_ids` | si hay datos | ids de `registers.sources` |
| `claim_ids` | si hay afirmaciones verificables | ids de `registers.claims` (deben estar `verified` o `partially`) |
| `refutes_ids` | si el segmento desmiente un mito | ids de afirmaciones con estado `false` que el segmento refuta (con su fuente en `source_ids`) |

## registers.json

- `sources[]`: `id` (F01…), `title`, `author`, `publisher`, `date`, `url`, `type` (official_report, academic, book, press, archive, other), `reliability` (A = informe oficial o revisado por pares; B = prensa de referencia o libro serio; C = secundaria; las fuentes C nunca sostienen un dato solas), `accessed`.
- `claims[]`: `id` (C01…), `text`, `source_ids`, `status` (verified, partially, unverified, false), `notes`.
- `assets[]`: `id` (A001…), `path`, `origin_url`, `author`, `license`, `license_url`, `attribution`, `modified`, `ai_generated`, `realistic_synthetic`, `notes`.

### Licencias admitidas (`license`)

`PD`, `PD-USGov`, `PD-old`, `CC0`, `CC-BY-2.0|3.0|4.0`, `CC-BY-SA-2.0|3.0|4.0` (con aviso), `Pexels`, `Pixabay`, `YT-AudioLibrary`, `own`, `generated`.
**Prohibidas:** cualquier licencia con `NC` o `ND`, `unknown`, `fair-use` (en este canal no se usa uso legítimo).
