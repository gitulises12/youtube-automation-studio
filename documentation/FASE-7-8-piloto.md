# FASES 7–8 — Integración y documental piloto

Fecha: 2026-11-30 · Estado: **entregado, pendiente de tu aprobación** (etapa 15)

## Resultado
**«Teton 1976: la presa que avisó»**: `projects/2026-11-teton-1976-la-presa-que-aviso/export/final.mp4` (7:24, 1080p).
Informe de entrega: `reports/production-report.md`. Revisión y aprobación en el panel (`abrir-panel.bat`).

## Cómo se produjo (el sistema completo, de punta a punta)
| Etapa | Cómo | Resultado |
|---|---|---|
| 1–2 Tema e investigación | Agente con la Skill `youtube-research` | Teton elegido entre 10 candidatos (4,30/5); 17 fuentes (10 A) |
| 3 Verificación | Agente **independiente** con `documentary-fact-checker` | 49 verificadas; disputas resueltas; riesgo de difamación señalado; **derechos de las fotos de la rotura bloqueados** |
| 4–5 Guion | `documentary-scriptwriter` + validador | 42 segmentos, 0 errores, 0 observaciones de estilo; **aprobado por el usuario en el panel** |
| 6–7 Storyboard y recursos | Nuevo generador `dam_section` (corte de la presa por capas), mapas con estados y ríos | 17 diagramas, 3 fotos PD-USGov, 5 fotos bloqueadas y no usadas |
| 8 Voz | **Qwen3-TTS 0.6B** (elegida por el usuario), con trabajador reanudable | 7,1 min de voz; ~2 h en CPU; sobrevivió a 2 cortes por memoria gracias a la reanudación |
| 9–11 Audio, montaje y subtítulos | Motor `studio` | −14,5 LUFS; duración exacta; 135 subtítulos (95 % anclados) |
| 12–13 Empaquetado | Miniaturas A/B y `make_metadata.py` (nuevo) | Título de 51 caracteres, 9 capítulos con tiempos reales, `privacy_status: private` |
| 14 Cumplimiento | Lista de 19 puntos | APROBADO CON ADVERTENCIAS |
| QC | `studio qc` + revisión visual de 15 fotogramas | 9/9 |

## Problemas encontrados y corregidos durante el piloto
1. **Voz robótica (Kokoro):** se probaron Qwen3-TTS (Apache-2.0) y Chatterbox (MIT) en entornos aislados; el usuario eligió Qwen. Ahora es la voz por defecto.
2. **Memoria (8 GB):** la generación de voz se cortó 2 veces. El trabajador guarda cada segmento al terminarlo y se reanuda sin repetir trabajo.
3. **Derechos:** las fotos más famosas del desastre resultaron ser de un empleado de un contratista privado; se bloquearon.
4. **Validador:** ahora distingue entre afirmar un mito y refutarlo (`refutes_ids`) y solo bloquea recursos sin licencia si se usan.
5. **Revisión visual:** mapas vacíos (faltaban fronteras de estados y ríos), recortes de escaneo, etiquetas de la línea de tiempo invertidas o fuera del borde. Todo corregido.
6. **Contador de etapas:** saltaba etapas al adelantar las miniaturas. Corregido.
7. **Consola de Windows (cp1252):** los scripts fallaban con tildes y símbolos al ejecutarse fuera de Claude Code. Ahora todos fuerzan UTF-8.
8. **Aprobaciones:** la protección de Claude Code impidió que yo registrara la aprobación del guion en nombre del usuario; el usuario la hizo en el panel. Es el comportamiento correcto.

## Tiempos reales de producción en este equipo
- Investigación y verificación (agentes): unos 40 min.
- Voz (Qwen, CPU): unas 2 h por 7 min de narración.
- Montaje: unos 9,5 min. Subtítulos: unos 4 min. QC: unos 1 min.

## Pendiente
- **Tu aprobación de la entrega** (etapa 15) y, después, la **Fase 9** (QA humana) y la **Fase 10** (API de YouTube, subida en privado y analítica).
- Mejoras recomendadas: música de la Biblioteca de audio de YouTube y episodios de 9–12 min.
