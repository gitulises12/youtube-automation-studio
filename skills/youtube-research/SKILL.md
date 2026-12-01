---
name: youtube-research
description: "Investigación para un canal documental de YouTube en español. Cubre dos cosas. (1) Mercado: elegir temas, analizar nichos, competidores, tendencias y huecos. (2) Documental: reunir fuentes fiables sobre un tema concreto. Úsala cuando el usuario pida ideas o temas para el próximo vídeo, quiera saber qué funciona en su nicho, pregunte por la competencia o tendencias, o empiece a investigar un documental (etapas 1 y 2), aunque no diga \"investigación\"."
---

# YouTube Research

Dos modos que comparten método: **fuentes primero, opinión después**. Todo dato acaba en `registers.json` con su fuente; si no se puede citar, no existe.

## Modo A — Selección de temas (etapa 1)

1. Lee `analytics/lessons.md` si existe: los resultados del canal mandan sobre las intuiciones.
2. Genera de 8 a 12 candidatos dentro del nicho (configurado en `config/channel.yaml`; por defecto, desastres e ingeniería con enfoque forense).
3. Para cada candidato, busca (WebSearch):
   - si existe un **informe oficial o una investigación pública** (NTSB, USGS, comisiones nacionales, tribunales) → facilidad de investigación;
   - **material visual con licencia libre** (Commons, archivos de gobiernos) → viabilidad de producción;
   - si hay **vídeos en español** sobre el caso y cómo lo enfocan → competencia y hueco;
   - el interés de búsqueda y si hay aniversarios próximos.
4. Puntúa con `references/topic-scorecard.md` y presenta los 3 mejores, cada uno con un ángulo concreto, la pregunta central y la fuente principal.
5. **Filtro de sensibilidad:** evita tragedias con menos de unos 5 años de antigüedad o con procesos judiciales abiertos, salvo que haya un ángulo informativo claro y respetuoso. Nunca construyas un vídeo sobre el sufrimiento de las víctimas.

## Modo B — Investigación documental (etapa 2)

1. Escribe `research/brief.md` (plantilla en `references/brief-template.md`) con la pregunta central que el documental responderá. Sin pregunta no hay historia.
2. Busca fuentes en este orden de prioridad:
   1. informes oficiales de investigación;
   2. literatura académica (Google Scholar, repositorios universitarios);
   3. libros de referencia;
   4. prensa de referencia de la época y retrospectiva;
   5. fuentes secundarias (incluida Wikipedia, **solo como mapa** para encontrar fuentes primarias, nunca como cita final).
3. Para investigaciones grandes, usa la Skill oficial `deep-research` si está disponible.
4. Registra cada fuente en `registers.json → sources` con su fiabilidad (A/B/C, definidas en el esquema).
5. Toma notas en `research/notes.md`. **Cada dato lleva su `[F0x]` y la página o sección.** Distingue con marcas:
   - `HECHO` (documentado);
   - `INTERPRETACIÓN` (de un autor concreto, citado);
   - `DISPUTA` (las fuentes discrepan; anota ambas versiones).
6. Al terminar, lista las **afirmaciones candidatas** (cifras, fechas, causas, citas textuales) para el verificador.

## Criterios de salida

- `brief.md` con pregunta central, ángulo y público.
- ≥5 fuentes, de las que ≥2 son de fiabilidad A. Si el caso no tiene ninguna fuente A, dilo explícitamente y valora descartarlo.
- Notas con citas trazables y la lista de afirmaciones candidatas.

## Errores habituales

- Repetir la narrativa popular del caso sin contrastarla. Muchos casos "famosos" tienen mitos asentados (por ejemplo, el colapso de Tacoma Narrows se suele explicar como "resonancia", pero la explicación aceptada en ingeniería es el flameo aeroelástico; véase Billah y Scanlan, 1991, *American Journal of Physics*). Buscar esas discrepancias es precisamente el valor del canal.
- Copiar la estructura de un vídeo existente. Ver la competencia sirve para encontrar huecos, no para replicar guiones.

## Referencias

- `references/topic-scorecard.md`: criterios de puntuación de temas.
- `references/brief-template.md`: plantilla del brief.
- `references/source-guide.md`: dónde buscar según el tipo de caso, y fuentes de imágenes con licencia.
