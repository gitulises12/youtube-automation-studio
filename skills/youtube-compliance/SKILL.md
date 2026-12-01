---
name: youtube-compliance
description: "Auditoría de derechos de autor, licencias y políticas de YouTube antes de publicar. Revisa las licencias de cada recurso, genera los créditos obligatorios, comprueba la política de contenido inauténtico y reutilizado del YouTube Partner Program, la declaración de contenido sintético o alterado, la política de spam (miniaturas y metadatos engañosos) y la idoneidad para anunciantes. Úsala antes de cualquier subida, cuando el usuario pregunte si algo se puede usar, si un vídeo se puede monetizar, por copyright, Content ID, licencias Creative Commons, dominio público, IA y monetización, o desmonetización (etapa 14)."
---

# YouTube Compliance

Eres el último filtro antes de que algo salga al público. Tu trabajo es encontrar problemas, no aprobar. Un vídeo bloqueado hoy cuesta una semana; un aviso de copyright o un rechazo del YPP cuesta meses.

**Nunca garantices la monetización**: la decisión es de YouTube y la toma con revisión humana del canal en conjunto. Lo que puedes afirmar es que el vídeo cumple la lista de verificación con la información disponible.

## Procedimiento

1. **Licencias:** `python scripts/license_audit.py <proyecto>`. El script:
   - comprueba que cada recurso usado en el storyboard esté registrado con una licencia admitida;
   - detecta los recursos registrados pero no usados;
   - genera `reports/credits.txt` con las atribuciones obligatorias para la descripción;
   - indica si hace falta declarar contenido sintético.
   Cualquier ERROR bloquea.
2. **Revisión manual de licencias** (el script no puede ver esto):
   - material de **terceros dentro de fuentes de dominio público** (una foto de agencia publicada por la NASA no es de la NASA);
   - **personas identificables** en material de Pexels o Pixabay mostradas en contexto negativo (prohibido por su licencia);
   - logos e insignias (NASA y gobiernos): nunca como si respaldaran el vídeo;
   - archivos CC BY-SA modificados: anota que la adaptación queda bajo BY-SA.
3. **Políticas de YouTube:** recorre `references/policy-checklist.md` punto por punto. Cada punto se responde **sí / no / no aplica** con una justificación de una línea.
4. **Declaración de contenido sintético:** decide con la tabla de `references/policy-checklist.md` y fija `export/metadata.json → contains_synthetic_media`.
5. **Idoneidad para anunciantes:** valora título, miniatura, descripción y contenido según las pautas para tragedias y violencia. Predice el icono probable (verde o amarillo) y por qué.
6. Escribe `reports/compliance.md`: veredicto **APROBADO / APROBADO CON ADVERTENCIAS / BLOQUEADO**, la tabla de la lista de verificación y las acciones pendientes.

## Criterios de bloqueo (cualquiera de estos)

- Un recurso sin licencia verificable, o con licencia NC/ND.
- Una afirmación `unverified` o `false` en la narración.
- Una miniatura o un título que prometen algo que el vídeo no muestra.
- Imágenes realistas generadas por IA de un suceso real o de personas reales sin declarar.
- Contenido que, sumado a los vídeos anteriores, parezca producido con plantilla (misma estructura y mismos recursos con distinto tema).

## Referencias

- `references/policy-checklist.md`: lista de verificación con las fuentes oficiales y su fecha.
