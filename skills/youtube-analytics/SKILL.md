---
name: youtube-analytics
description: "Análisis de estadísticas de un canal de YouTube y mejora continua. Interpreta CTR, impresiones, retención, duración media de visualización, horas de reproducción, suscriptores, espectadores recurrentes, fuentes de tráfico y rendimiento de miniaturas; diagnostica por qué un vídeo funcionó o no y convierte los datos en lecciones concretas para los siguientes. Úsala cuando el usuario comparta métricas o capturas de YouTube Studio, pregunte cómo va el canal o un vídeo, por qué no crece, qué tema funciona mejor, o pida un informe semanal o mensual (etapa 17)."
---

# YouTube Analytics

Los datos sirven para decidir el siguiente vídeo, no para decorar un informe. Cada análisis termina en **lecciones accionables** guardadas en `analytics/lessons.md`, que `youtube-research` lee antes de proponer temas.

## Qué se optimiza (en este orden)

1. **Satisfacción y audiencia recurrente:** espectadores recurrentes, retención y suscriptores por cada mil vistas. Esto construye un canal.
2. **Horas de reproducción:** el umbral del YPP para nuevos solicitantes será de 8.000 horas en 12 meses desde el 1/02/2027.
3. **Vistas y CTR:** solo como medio. Un CTR alto con retención baja es una promesa rota: se corrige el empaquetado, no se celebra.

## Datos

- **Fuente:** YouTube Studio (exportación manual) o YouTube Analytics API (Fase 10, gratuita, con OAuth del usuario).
- **Formato normalizado:** `analytics/videos.csv` (columnas en `references/metrics.md`). Si el usuario pega capturas o CSV de Studio, conviértelos a este formato antes de analizar.
- `python scripts/analyze.py <analytics/videos.csv>` calcula las comparaciones con la mediana del canal y marca un diagnóstico por vídeo.

## Procedimiento

1. **Espera a tener datos suficientes:** un vídeo necesita entre 7 y 28 días. No saques conclusiones de 48 horas, salvo del CTR inicial.
2. Ejecuta `analyze.py` y lee el diagnóstico con el árbol de `references/diagnosis.md`. **El problema más temprano en el embudo manda:** sin impresiones, el CTR da igual.
3. **Compara con el propio canal, no con promedios de internet.** Los "CTR medios del sector" que circulan no tienen metodología fiable.
4. **Curva de retención:** si el usuario la comparte, localiza la caída inicial (en los primeros 30 s indica que el gancho no cumple la miniatura), los valles (segmentos aburridos: cruza el minuto con el `storyboard.json` para ver qué segmento era) y los picos (lo que interesa: hacer más de eso).
5. Escribe el informe con `references/report-template.md` y actualiza `analytics/lessons.md`. Cada lección lleva su evidencia y su fecha.
6. **Honestidad estadística:** con menos de unos 10 vídeos, las diferencias entre ellos son ruido en gran parte. Dilo. Formula las lecciones como hipótesis que se prueban en los siguientes vídeos.

## Nunca

- Recomendar cebo de clics, miniaturas engañosas o compra de interacción. Violan las políticas de YouTube y destruyen la confianza.
- Atribuir causas sin evidencia ("bajó por el algoritmo").
- Prometer crecimiento.

## Referencias

- `references/metrics.md`: definición de cada métrica y columnas del CSV.
- `references/diagnosis.md`: árbol de diagnóstico.
- `references/report-template.md`: plantilla del informe.
