---
name: thumbnail-and-packaging
description: "Empaquetado de vídeos de YouTube: miniatura, título, descripción, capítulos, etiquetas y SEO para un canal documental en español. Diseña título y miniatura como una sola promesa honesta, genera variantes para pruebas A/B y prepara metadata.json para la subida. Úsala para miniaturas, títulos, descripciones, capítulos, palabras clave, SEO, CTR o \"cómo hago que hagan clic\", y para preparar la publicación (etapas 12 y 13)."
---

# Thumbnail and Packaging

El título y la miniatura son la promesa; el vídeo es el cumplimiento. Una promesa que el vídeo no cumple sube el CTR un día y hunde la retención, la recomendación y la confianza para siempre. Además, las miniaturas engañosas violan la política de spam de YouTube.

## Procedimiento

1. **Encuentra la promesa** en una frase: ¿qué pregunta responde el vídeo y por qué alguien querría saberlo hoy? Sale del brief y del gancho.
2. **Escribe 5–8 títulos** con `references/title-formulas.md`, quédate con 3 y ordénalos. Criterios:
   - ≤60 caracteres (los móviles cortan a partir de ahí);
   - la palabra clave principal en la primera mitad;
   - curiosidad sin mentir.
3. **Diseña 2–3 miniaturas** que complementen el título, sin repetirlo, con `references/thumbnail-spec.md`. Tienen que leerse en 3 segundos y a 168×94 px (el tamaño de la lista de sugerencias). Puedes usar la Skill oficial `canvas-design` para la composición. El motor genera el PNG final con la plantilla del canal (`.venv/Scripts/python -m studio thumbnail <proyecto>`, que lee `export/thumbnail_spec.json`; formato en `references/thumbnail-spec.md`).
4. **Comprueba cada par título y miniatura:** ¿el vídeo muestra lo que promete en el primer minuto? Si no, cambia el par, no el vídeo.
5. **Descripción** (plantilla en `references/description-template.md`):
   - las 2 primeras líneas son lo único visible sin desplegar: deben enganchar e incluir la palabra clave;
   - capítulos con marcas de tiempo reales del montaje (el primero en 0:00, mínimo 3, cada uno de 10 s o más);
   - fuentes principales y créditos de **todas** las licencias que exigen atribución (los genera `youtube-compliance`).
6. **Etiquetas:** 5–10, en español, específicas (nombre del caso, lugar, año, tipo de fallo). Pesan poco en el SEO; no las rellenes.
7. Guarda todo en `export/metadata.json`:
   ```json
   {"title": "...", "title_alternatives": ["...", "..."], "description": "...", "tags": ["..."],
    "category_id": 27, "default_language": "es", "made_for_kids": false,
    "contains_synthetic_media": false, "privacy_status": "private", "thumbnail": "export/thumbnail.png",
    "thumbnail_alternatives": ["export/thumbnail_b.png"]}
   ```
   - `category_id` 27 = Educación.
   - `privacy_status` **siempre "private"**.
   - `contains_synthetic_media` lo fija `youtube-compliance`.

## Pruebas A/B

YouTube Studio tiene "Probar y comparar" para miniaturas y títulos, y elige la ganadora por tiempo de visualización, no por clics. Entrega siempre 2–3 variantes realmente distintas (no cambies solo un color) para que el usuario las cargue.

## Referencias

- `references/thumbnail-spec.md`: especificaciones y estilo de CAUSA RAÍZ.
- `references/title-formulas.md`: patrones de título.
- `references/description-template.md`: plantilla de descripción.
