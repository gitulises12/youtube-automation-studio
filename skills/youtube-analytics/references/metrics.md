# Métricas y formato normalizado

## analytics/videos.csv (UTF-8, coma como separador, punto decimal)
| Columna | Significado | En YouTube Studio |
|---|---|---|
| `video_id` | ID del vídeo | — |
| `title` | Título | — |
| `published` | AAAA-MM-DD | Fecha de publicación |
| `days` | Días de datos incluidos (7, 28…) | Periodo del informe |
| `impressions` | Veces que se mostró la miniatura | Impresiones |
| `ctr` | Porcentaje de clics sobre impresiones (0–100) | CTR de las impresiones |
| `views` | Visualizaciones | Visualizaciones |
| `avg_view_s` | Duración media de visualización en segundos | Duración media de visualización |
| `duration_s` | Duración del vídeo en segundos | — |
| `watch_hours` | Horas de reproducción | Tiempo de visualización (horas) |
| `subs_gained` | Suscriptores netos ganados | Suscriptores |
| `returning_pct` | Porcentaje de espectadores recurrentes (0–100, opcional) | Espectadores recurrentes |
| `browse_pct`, `suggested_pct`, `search_pct` | Fuentes de tráfico (porcentaje, opcional) | Fuentes de tráfico |

## Derivadas (las calcula analyze.py)
- `avg_pct_viewed` = avg_view_s / duration_s
- `subs_per_1k` = subs_gained / views × 1000
- Se comparan siempre con la **mediana del canal** (con menos de 5 vídeos, con la de los que haya, y se avisa).

## Notas
- Las impresiones solo cuentan las de YouTube (no los enlaces externos); el CTR tiende a bajar cuando un vídeo llega a audiencias más amplias, y eso no es necesariamente malo.
- Desde el 16/11/2026, YouTube añade a las vistas estimaciones de audiencia compartida en TV. Afecta a las comparaciones de antes y después de esa fecha.
