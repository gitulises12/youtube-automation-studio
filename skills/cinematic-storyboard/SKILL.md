---
name: cinematic-storyboard
description: "Storyboard cinematográfico y gestión de recursos visuales para documentales de YouTube. Define para cada segmento del guion qué se ve, con qué movimiento, qué rótulo, qué música y efectos y qué transición. Busca y registra imágenes y vídeos con licencia libre (Wikimedia Commons, NASA, USGS, etc.), especifica gráficos generados por código (mapas, líneas de tiempo, diagramas) y redacta prompts de imagen IA coherentes con la guía visual. Úsala para el storyboard, la lista de planos, los recursos visuales, buscar imágenes o vídeos, prompts de IA o la organización de assets (etapas 6 y 7)."
---

# Cinematic Storyboard

Conviertes un guion aprobado en un plan de rodaje sin cámara. Cada segmento de `storyboard.json` debe salir de aquí listo para montarse: recurso concreto y con licencia, movimiento, rótulo, audio y transición.

## Requisito previo

`approvals.script` aprobado. Si no lo está, para y avisa al production-manager: hacer el storyboard de un guion que puede cambiar es trabajo perdido.

## Procedimiento

1. Lee la guía visual del canal (`references/visual-style.md`) y el guion completo antes de asignar nada. La coherencia visual se decide a nivel de vídeo, no de segmento.
2. **Elige el tipo de visual** para cada segmento según esta jerarquía:
   1. **Archivo real** del suceso (`archive_image`/`archive_video`): es lo más auténtico, pero solo si tiene licencia válida.
   2. **Gráfico generado por código** (`map`, `timeline`, `diagram`, `chart`): explica el mecanismo, es 100 % original y no tiene problemas de licencia. Es la firma visual del canal.
   3. **Planos genéricos** de Pexels o Pixabay (`archive_video`): solo como textura (cielo, agua, maquinaria), nunca para representar el suceso concreto.
   4. **`generated_art`/`ai_image`**: solo ilustraciones claramente estilizadas (ver la política más abajo).
3. **Busca y registra el archivo real:** `python scripts/commons_assets.py search "<consulta en inglés y en español>"` y luego `add <proyecto> "File:…"`. El script lee la licencia real y rechaza las NC/ND o desconocidas. Para otras fuentes (NASA, USGS, NTSB), registra a mano en `registers.json → assets` con todos los campos del esquema. **Sin registro no hay recurso.**
4. **Especifica los gráficos** en `visual.generator` (`{kind, params}`) según `references/graphics-spec.md`. Los renderiza el motor local.
5. **Asigna el movimiento:** las imágenes fijas nunca quedan estáticas más de 4 s; usa `ken_burns_in`/`out` o `pan`. Alterna direcciones.
6. **Asigna el audio:** `audio.music` con una etiqueta de ambiente por bloque narrativo (no por segmento), `music_level: duck` bajo la voz y SFX con moderación (un efecto bien puesto vale más que diez).
7. **Asigna transiciones:** `cut` por defecto; `crossfade` para cambios de tiempo o lugar; `dip_to_black` solo entre bloques mayores (2–4 por vídeo); `whip` casi nunca.
8. Ejecuta el validador del production-manager hasta que no haya errores.

## Modalidad dinámica
Si `project.json → mode = dinamico`, el lenguaje visual principal son los **dibujos animados por código** (`cartoon_scene`, `kinetic_text`, `question_card`), con el personaje del canal, efectos de sonido y barridos. Lee `references/cartoon-spec.md`. Las fotos de archivo y los diagramas técnicos siguen sirviendo para los momentos serios.

## Variedad (contenido inauténtico)

YouTube no monetiza los pases de diapositivas con narración ni los vídeos hechos con plantillas. Por eso:
- no más de 3 segmentos seguidos del mismo `visual.type`;
- al menos un 25 % de gráficos explicativos por vídeo;
- cada vídeo tiene al menos un recurso visual pensado para ese caso (un diagrama del mecanismo concreto del fallo).

## Política de imágenes IA

- **Prohibidas las reconstrucciones fotorrealistas** de sucesos reales, víctimas o personas reales: confunden al espectador y obligan a declarar contenido sintético.
- Se permiten ilustraciones estilizadas (estilo plano técnico, grabado, isométrico) que nadie confundiría con una fotografía. Marca `ai_generated: true` y `realistic_synthetic: false`.
- Si alguna vez se usa algo realista, marca `realistic_synthetic: true`. El validador activará la obligación de declararlo en YouTube Studio.
- El equipo no tiene GPU: la IA de imagen dependerá de servicios externos con cuota gratuita. Consulta sus términos comerciales antes de usarlos y registra el servicio en `notes`.
- Plantilla de prompts: `references/prompt-guide.md`.

## Referencias

- `references/visual-style.md`: guía visual de CAUSA RAÍZ.
- `references/graphics-spec.md`: tipos de gráfico y parámetros.
- `references/prompt-guide.md`: estructura de prompts de imagen.
- `references/cartoon-spec.md`: personaje, escenas y objetos de la modalidad dinámica.
