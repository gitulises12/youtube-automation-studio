# FASE 6 — Panel de gestión local

Fecha: 2026-11-30 · Estado: completada y probada

## Evaluación de viabilidad
El panel aporta valor real en lo que la terminal hace mal: **ver el vídeo y las miniaturas**, **aprobar o rechazar con un clic** y **tener una vista de conjunto**. La gestión conversacional (crear, investigar, escribir) sigue siendo cosa de Claude Code. Por eso es un panel ligero:
- solo biblioteca estándar de Python (`http.server`), sin frameworks;
- un único HTML con JavaScript sin dependencias;
- accesible solo desde este PC (127.0.0.1).

## Archivos
- `dashboard/server.py`: API y servidor de archivos (vídeo con peticiones por tramos, para poder avanzar y retroceder en el reproductor).
- `dashboard/index.html`: interfaz con la marca CAUSA RAÍZ (IBM Plex servida localmente).
- `abrir-panel.bat`: se abre con doble clic.

## Funciones (según lo pedido)
| Pedido | Dónde |
|---|---|
| Crear proyectos | Barra lateral → «Crear» |
| Ver el estado de producción | Lista lateral (etiquetas «TE ESPERA», errores, vídeo) y línea de 17 etapas con las puertas marcadas |
| Consultar investigaciones | Pestaña Investigación: brief, fuentes con fiabilidad, afirmaciones con estado, verificación, notas |
| Revisar guiones | Pestaña Guion: segmentos con narración, imagen, afirmaciones y duración real, más el guion legible |
| Gestionar recursos | Pestaña Recursos: cuadrícula con licencia (en rojo si NC/ND/desconocida), autor, origen y créditos |
| Revisar exportaciones | Pestaña Vídeo: reproductor con subtítulos, miniaturas A/B, QC, cumplimiento, metadatos |
| Aprobar o rechazar | Puertas de guion y de entrega (el rechazo exige un comentario; hay confirmación) |
| Consultar estadísticas | Botón «Analítica del canal» (lee `analytics/videos.csv` con `analyze.py`) |
| Enlaces directos | `#<proyecto>/<pestaña>` |

## Pruebas ejecutadas
- **API:** lista y detalle de proyectos, creación y aprobación.
- **Seguridad:**
  - salir de la carpeta del proyecto con `../` (incluso codificado): 403;
  - slug malicioso: 403;
  - POST desde otro origen: 403;
  - cuerpo que no está en UTF‑8: 400;
  - rechazo sin comentario: 400.
- **Vídeo por tramos:** 206 Partial Content correcto.
- **Visual:** capturas con Edge sin ventana de las pestañas Resumen, Guion y Vídeo (Playwright no pudo usarse porque Chrome no está instalado; Edge viene con Windows).
- **Autopruebas:** 10/10 (se añadió la prueba del orden de las puertas).

## Problemas encontrados y corregidos
1. **Grave — las puertas no imponían orden:** se podía aprobar la *entrega* de un proyecto recién creado y saltar a la etapa 16. Ahora:
   - el guion solo se aprueba desde la etapa 5;
   - la entrega, con el guion aprobado y en la etapa 15;
   - la publicación, con la entrega aprobada.
   Cubierto por una autoprueba.
2. Los comentarios con acentos rompían la respuesta del panel (codificación cp1252 de los procesos hijos). Ahora se fuerza UTF‑8 y hay una captura general de errores.
3. El motor no avanzaba el contador de etapa. Ahora lo avanza, sin cruzar nunca las puertas 5 y 15.
4. Retoques: portada del vídeo, duraciones con un decimal, voz legible, cabecera sin repeticiones.

## Limitaciones
- No hay un editor de guion en el panel, a propósito: los cambios se piden a Claude, que mantiene la coherencia de `storyboard.json`, las afirmaciones y la validación.
- El panel no lanza renders (son procesos de 30–60 min); se lanzan desde Claude Code o la terminal.
- El proyecto de prueba sigue mostrando «etapa 1» porque se creó antes del arreglo del contador; los proyectos nuevos avanzan bien.
