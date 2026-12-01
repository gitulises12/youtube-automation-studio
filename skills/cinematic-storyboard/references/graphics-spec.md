# Gráficos generados por código (`visual.generator`)

Los renderiza el motor local (`studio/graphics.py`) con la paleta del canal. Todos se animan a 30 fps durante `est_seconds`.

| kind | params | Resultado |
|---|---|---|
| `map_route` | `from: [lat, lon]`, `to: [lat, lon]`, `labels: [str, str]`, `distance_label`, `zoom` opcional (grados de margen) | Mapa base (Natural Earth, dominio público) y una línea que se dibuja de A a B |
| `map_point` | `at: [lat, lon]`, `label`, `radius_km` opcional | Mapa con un punto y, opcionalmente, un área afectada |
| `timeline` | `events: [{date, label}]`, `highlight` índice | Línea de tiempo horizontal que avanza; el evento destacado va en ámbar |
| `countdown` | `start: "T-47:00"`, `end: "T-00:00"`, `label` | Cuenta atrás en Plex Mono |
| `chart_bar` / `chart_line` | `series: [{label, values}]`, `x: [...]`, `unit`, `source` | Gráfico que crece; la fuente aparece siempre en la esquina |
| `diagram` | **Todavía no soportado como generador** (no hay rasterizador SVG instalado). Mientras tanto: dibuja el diagrama como PNG (`license: own`) y úsalo como `archive_image` con `motion: static` | — |
| `title_card` | `text`, `sub` | Rótulo de bloque o capítulo |
| `data_card` | `value`, `prefix`, `suffix`, `context`, `source` | Cifra grande que cuenta hasta el valor, con su contexto |

**Diagramas del mecanismo del fallo:** se dibujan como SVG con capas (`id`) y se guardan en `assets/graphics/`. Regístralos como `license: own`. Son el recurso más valioso del canal: explican lo que el archivo solo muestra.
