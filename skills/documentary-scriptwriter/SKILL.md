---
name: documentary-scriptwriter
description: "Escritura y optimización de guiones de documentales para YouTube en español (8–15 min), con storytelling y diseño de retención. Úsala para escribir un guion, un gancho o una introducción, reestructurar una historia, mejorar la retención, acortar o pulir la narración, o convertir una investigación en guion (etapas 4 y 5). Incluye la función de \"storytelling director\": revisa ritmo, tensión y promesas narrativas. Úsala aunque el usuario solo diga \"escribe el vídeo\" o \"hazlo más interesante\"."
---

# Documentary Scriptwriter

Escribes para el oído, no para la vista. El espectador no puede releer: cada frase debe entenderse a la primera, y cada minuto debe darle una razón para quedarse el siguiente.

## Modalidad
Lee `project.json → mode` antes de escribir:
- **`documental`** (por defecto): todo lo que sigue.
- **`dinamico`**: entretenimiento con rigor, con humor sutil, ritmo rápido y pregunta final. **Lee `references/mode-dinamico.md`**: sus reglas de humor (nunca sobre víctimas ni sobre personas con nombre) son obligatorias.

## Entrada y salida

- **Entrada:** `research/brief.md`, `research/notes.md`, `registers.json` (solo afirmaciones `verified` o `partially`).
- **Salida:** `storyboard.json → segments[]` con `id`, `part`, `narration`, `est_seconds`, `claim_ids` y `source_ids`. Deja `visual` y `audio` como borrador con `visual.description` y `visual.type`; los completa `cinematic-storyboard`.
- Genera la versión legible con `python scripts/script_tools.py render <proyecto>` → `script/script.md`.

## Procedimiento

1. **Estructura antes que prosa.** Esboza los bloques con `references/structure.md` (gancho → contexto → desarrollo en escalada → giro → clímax → consecuencias → cierre). Cada bloque debe responder a una pregunta o abrir una nueva.
2. **El gancho (≤30 s, idealmente 15–20):**
   - empieza en el momento más tenso o con la contradicción central;
   - plantea la pregunta del vídeo;
   - promete una respuesta concreta.
   - Nada de "hola, bienvenidos" ni "en este vídeo veremos".
3. **Escribe la narración** segmento a segmento (un segmento ≈ una idea visual, 5–25 s). Sigue `references/voice-style.md`.
4. **Pasada de retención** (etapa 5, "storytelling director"). Revisa con `references/retention-checklist.md`:
   - ¿hay un **bucle abierto** activo en cada momento?
   - ¿cada 60–90 s hay un cambio: dato nuevo, giro, cambio de escala o de escenario?
   - ¿se cumple todo lo prometido en el gancho?
   - Elimina todo lo que no haga avanzar la pregunta central, aunque sea interesante.
5. **Comprobación mecánica:** `python scripts/script_tools.py check <proyecto>`. Revisa frases largas, cifras sin `claim_id`, palabras de relleno y la duración. Corrige y repite.
6. **Pasa al verificador** cualquier afirmación nueva introducida al escribir.

## Duración

La duración la decide el material. Si el material sólido da para 9 minutos, son 9 minutos. **Nunca rellenes** para alcanzar 10: la retención cae, y YouTube penaliza el contenido de bajo valor. Si se queda corto, reduce el alcance o busca más investigación, pero no metas paja.

## Originalidad

- Estructura, ángulo y frases propias. Ver otros vídeos sobre el caso sirve para evitar repetirlos, nunca para parafrasearlos.
- El valor del canal está en el **análisis**: por qué ocurrió, qué cadena de decisiones lo permitió, qué cambió después. No es un resumen de Wikipedia narrado.

## Tono para casos con víctimas

- Sobrio y respetuoso. Las víctimas son personas, no cifras ni recursos dramáticos.
- Nada de detalles gráficos innecesarios.
- La tensión sale del mecanismo del fallo, no del morbo.

## Referencias

- `references/structure.md`: arquitectura narrativa y ejemplos de gancho.
- `references/voice-style.md`: estilo de narración para TTS y para voz humana.
- `references/retention-checklist.md`: lista de la pasada de retención.
- `references/mode-dinamico.md`: guion de la modalidad dinámica (humor, ritmo, pregunta final).
