# FASE 1 — Auditoría de capacidades, Skills y entorno

Fecha: 2026-11-30 · Estado: completada, pendiente de tu aprobación

Todo lo que aparece aquí se comprobó en este equipo. Lo que no se pudo comprobar está marcado como **sin verificar**.

---

## 0. Resumen ejecutivo

1. **El sistema es viable con $0 adicionales**, pero el equipo marca el diseño: portátil i5‑8250U, 8 GB de RAM, gráfica integrada Intel UHD 620 y **sin GPU dedicada**.
2. **Bloqueo inmediato: espacio en disco.** Quedan 7,6 GB libres en C: y 4,1 GB en D:. Un solo documental necesita entre 5 y 15 GB de espacio de trabajo. Hay que liberar espacio antes de la Fase 5 (ver §6).
3. **No es viable generar imágenes ni vídeo con IA en local** (Stable Diffusion y similares) con este hardware. Esto **influye en la elección del nicho**: hay que priorizar temas con mucho material de archivo de dominio público o con licencia libre, más gráficos generados por código (mapas, líneas de tiempo, tipografía animada).
4. Narración, subtítulos y montaje **sí son viables en local** en CPU: Piper o Kokoro para la voz, faster‑whisper para los subtítulos y FFmpeg para el montaje.
5. De las 7 Skills oficiales que pediste revisar, **3 están instaladas** (skill-creator, las document skills docx/pdf/pptx/xlsx y frontend-design). Las otras 4 **existen en el repositorio oficial `anthropics/skills`, pero no están instaladas**.
6. Recomiendo **reducir las 18 Skills personalizadas a 10**. Varias se solapan y duplicarían instrucciones (ver §3).

---

## 1. Skills oficiales encontradas

### 1.1 Instaladas y verificadas en este equipo

| Skill | Dónde | Origen | ¿Útil para el proyecto? |
|---|---|---|---|
| `skill-creator` | `~/.claude/skills/synced/…` y el plugin `skill-creator@claude-plugins-official` | Anthropic | **Sí, imprescindible.** Incluye `package_skill.py`, `quick_validate.py` y `run_eval.py`: sirve para crear, validar, probar y empaquetar en ZIP. |
| `docx` | synced | Anthropic (document skills) | Sí: informes de producción y guiones en Word. |
| `pdf` | synced | Anthropic | Sí: leer fuentes académicas y exportar dosieres. |
| `xlsx` | synced | Anthropic | Sí: registro de licencias y analítica. |
| `pptx` | synced | Anthropic | Poco: quizá para presentar storyboards. |
| `frontend-design` | plugin `frontend-design@claude-plugins-official` v1.1.1 | Anthropic | Sí: estética del panel y del sistema visual de miniaturas. |
| `deep-research` | synced | Anthropic | **Sí, clave** para las etapas 1‑3 (investigación con varias fuentes). |
| `docs` | synced | Anthropic | Sí: documentos editables en claude.ai (guiones para revisar y comentar). |
| `google-workspace` | synced | Anthropic | Opcional (Drive no está conectado; requiere autenticación). |
| `computer-use`, `built-in-browser` | synced | Anthropic | **No aplicables aquí**: requieren Cowork en la app de escritorio. |
| `chrome-browser` | synced | Anthropic | Solo si instalas la extensión Claude in Chrome. |
| `morning`, `import-memory` | synced | Anthropic | No relevantes. |
| `dataviz`, `artifact-design` | integradas en Claude Code | Anthropic | Sí: gráficos de analítica y panel. |

Plugins oficiales instalados que también sirven: **playwright** (automatización de navegador, sirve para probar el panel y sustituye a `webapp-testing`), **plugin-dev** y **hookify**.
**github** falló al conectar (error de autorización) y no se necesita en esta fase.

### 1.2 Existen en `anthropics/skills`, pero NO están instaladas

Contenido verificado del repositorio público: `algorithmic-art, brand-guidelines, canvas-design, claude-api, doc-coauthoring, docx, frontend-design, internal-comms, mcp-builder, pdf, pptx, skill-creator, slack-gif-creator, theme-factory, web-artifacts-builder, webapp-testing, xlsx…`

| Skill | Recomendación |
|---|---|
| `canvas-design` | **Instalar.** Composición visual estática en PNG/PDF; buena base para miniaturas y para la identidad del canal. |
| `algorithmic-art` | Opcional. Arte generativo con p5.js para fondos y texturas propias (es material 100 % original, sin problemas de licencia). |
| `theme-factory` | Opcional. Paletas y tipografías para las propuestas de marca (Fase 2‑3). |
| `webapp-testing` | **No hace falta**: el plugin Playwright ya instalado cubre lo mismo. |
| `slack-gif-creator` | **Descartar**: está pensada para GIF de Slack y no aporta nada a vídeo en 1080p. |
| `brand-guidelines` | **Descartar**: contiene la marca de Anthropic, no un generador de marcas. |

Instalación (cuando la apruebes), desde Claude Code: `/plugin marketplace add anthropics/skills` y después instalar solo las elegidas.

---

## 2. Skills que conviene reutilizar (en lugar de duplicarlas)

| Necesidad del proyecto | Skill oficial reutilizada |
|---|---|
| Crear, probar y empaquetar Skills | `skill-creator` |
| Investigación con varias fuentes y síntesis | `deep-research` (lo envolvemos con un procedimiento de verificación propio) |
| Informes, dosieres y registro de licencias | `docx`, `pdf`, `xlsx` |
| Diseño del panel y del lenguaje visual | `frontend-design`, `artifact-design` |
| Gráficos de analítica | `dataviz` |
| Composición de miniaturas | `canvas-design` (por instalar) |
| Pruebas del panel | plugin `playwright` |

---

## 3. Skills que debemos desarrollar

Pediste 18. Varias pares comparten casi todo el contexto: separarlas duplicaría instrucciones y haría que se activaran a la vez. **Propuesta: 10 Skills** (requiere tu aprobación):

| # | Skill propuesta | Integra tus Skills originales | Por qué juntarlas |
|---|---|---|---|
| 1 | `production-manager` | production-manager | Orquestador: estado del proyecto, etapa siguiente y qué Skill usar. |
| 2 | `youtube-research` | market-research + trend-research | Mismas fuentes y métodos; se diferencian solo en el horizonte temporal. |
| 3 | `documentary-fact-checker` | fact-checker | Debe ser independiente del guionista (es un control cruzado). |
| 4 | `documentary-scriptwriter` | scriptwriter + storytelling-director | La retención se diseña al escribir, no después. |
| 5 | `cinematic-storyboard` | storyboard + ai-image-prompt-engineer + visual-asset-manager | El storyboard define cada plano, su prompt y el recurso con su licencia. |
| 6 | `voice-and-audio` | voiceover-producer + audio-production | Una sola cadena: narración → música → mezcla → normalización. |
| 7 | `automated-video-editor` | video-editor + subtitle-generator | Los subtítulos salen del mismo guion y de los mismos tiempos del montaje. |
| 8 | `thumbnail-and-packaging` | thumbnail-designer + seo-publisher | Título, miniatura y descripción se diseñan como una sola promesa. |
| 9 | `youtube-compliance` | copyright-compliance + policy-auditor | Una única auditoría previa a la publicación con un checklist unificado. |
| 10 | `youtube-analytics` | analytics | Cierra el ciclo y alimenta a `youtube-research`. |

Si prefieres mantener las 18, es posible; el coste es más mantenimiento y Skills que se pisan entre sí.

---

## 4. Capacidades nativas disponibles (verificadas)

| Capacidad | Estado | Uso en el proyecto |
|---|---|---|
| Lectura y escritura de archivos, Bash/PowerShell | ✅ | Todo el sistema local |
| Python 3.12.10 (incluye tkinter, sqlite3, wave, zipfile) | ✅ | Automatizaciones; SQLite para el estado de producción |
| Node 24, npm, Git, GitHub CLI | ✅ | Panel (opcional), control de versiones |
| winget 1.29 | ✅ | Instalar FFmpeg y otras herramientas de forma limpia |
| WebSearch y lectura de páginas web | ✅ | Investigación, tendencias y fuentes |
| Subagentes y Workflows | ✅ | Investigación en paralelo y verificación cruzada |
| Playwright (navegador) | ✅ conectado | Probar el panel |
| Artifacts y Claude Docs | ✅ | Revisar guiones y paneles en claude.ai |
| Tareas programadas (`/schedule`, `/loop`) | ✅ disponibles | Informes semanales de analítica |
| Red: Wikimedia Commons, Openverse, PyPI, Hugging Face | ✅ HTTP 200 | Recursos libres y modelos |
| Pexels API | ⚠️ HTTP 401 sin clave | Necesita una clave gratuita (registro tuyo) |
| Generar imágenes, audio o vídeo de forma nativa | ❌ | Claude no genera medios: se hace con herramientas locales |
| Ver vídeos o escuchar audio | ❌ | La revisión audiovisual final es humana (tú) |

---

## 5. Herramientas gratuitas recomendadas

Estado: ✅ instalada · ⬇️ disponible en winget/PyPI (comprobado, sin instalar) · ⚠️ con restricciones

### Núcleo (necesario)

| Herramienta | Estado | Tamaño aprox. | Función | Observaciones |
|---|---|---|---|---|
| **FFmpeg 9.1** | ⬇️ winget `Gyan.FFmpeg` | ~200 MB | Motor de montaje, mezcla, subtítulos incrustados, exportación | Imprescindible. Probaremos la codificación por hardware Intel QSV (`h264_qsv`) de la UHD 620 para acelerar las exportaciones (**sin verificar** hasta instalar). |
| Pillow + numpy | ⬇️ PyPI | ~60 MB | Miniaturas, tarjetas de texto, efecto Ken Burns, procesado de imágenes | |
| **faster-whisper** | ⬇️ PyPI | ~150 MB + modelo `small` (~480 MB) | Subtítulos y alineación con marcas de tiempo | En CPU con int8. Como tendremos el guion exacto, Whisper solo sirve para **alinear** tiempos y no para transcribir; eso evita errores de texto. |
| **Piper TTS** | ⬇️ PyPI `piper-tts` | ~30 MB + ~60 MB por voz | Narración local en español (voces es_ES y es_MX) | Rápido en CPU. Calidad aceptable, pero algo robótica. **La licencia de cada voz es distinta**: hay que revisarla antes del uso comercial. |
| **Kokoro (ONNX)** | ⬇️ PyPI `kokoro-onnx` | ~350 MB | Narración local de mayor calidad (Apache 2.0) | Candidata. Hay que comprobar la calidad del español en una prueba real (**sin verificar**). |
| SQLite (stdlib) | ✅ | 0 | Estado de proyectos, recursos y licencias | |

### Opcionales

| Herramienta | Estado | Uso | Nota |
|---|---|---|---|
| Kdenlive 26.08 | ⬇️ winget | Retoques manuales del montaje | Alternativa ligera a DaVinci |
| Audacity 4.0 | ⬇️ winget | Revisión y limpieza manual de audio | La mezcla automática la hará FFmpeg |
| GIMP 3.2 / ImageMagick 7.1 | ⬇️ winget | Retoques de miniaturas | Pillow cubre lo automático |
| OBS Studio 33 | ⬇️ winget | Grabar pantalla (mapas interactivos, demostraciones) | Solo si el nicho lo requiere |
| edge-tts | ⬇️ PyPI | Voces neuronales de gran calidad | ⚠️ Usa un servicio no oficial de Microsoft, sin licencia comercial clara. **No recomiendo depender de él para un canal monetizado.** |
| **Tu propia voz** | — | Narración | Sigue siendo un canal sin rostro. Es la opción de mayor calidad y la que más protege frente a la política de contenido inauténtico. |

### No viables en este equipo

| Herramienta | Motivo |
|---|---|
| **DaVinci Resolve** | Exige GPU dedicada con VRAM suficiente; la Intel UHD 620 no la cumple. Además no está en winget. |
| Stable Diffusion / SDXL / Flux / vídeo con IA local | Sin GPU y con 8 GB de RAM: varios minutos por imagen con resultados pobres, o directamente imposible. |
| Whisper `large` | Demasiado lento y pesado para 8 GB de RAM. `small` o `medium` bastan para alinear tiempos. |

### Fuentes de recursos audiovisuales (gratuitas)

| Fuente | Licencias | Acceso |
|---|---|---|
| Wikimedia Commons | Dominio público, CC BY, CC BY‑SA (varía por archivo) | API abierta ✅ |
| Openverse | Agrega CC y dominio público | API abierta ✅ |
| NASA, Library of Congress, Internet Archive, Europeana, archivos nacionales | Mucho dominio público (hay que verificarlo archivo por archivo) | Abierto |
| Pexels / Pixabay | Licencia propia: uso libre, pero sin redistribución tal cual | Clave gratuita |
| Biblioteca de audio de YouTube | Gratuita para YouTube; algunas pistas exigen atribución | Descarga manual (no tiene API) |
| Free Music Archive, Incompetech | CC BY u otras (requieren atribución) | Abierto |
| Generadores de imágenes IA en la nube con plan gratuito | ⚠️ Cuotas y términos comerciales cambiantes | Evaluar caso por caso en la Fase 5 |

**Publicación y analítica:** YouTube Data API v3 y YouTube Analytics API son gratuitas (cuota de 10 000 unidades al día; una subida cuesta unas 1 600). Requieren que crees un proyecto en Google Cloud (gratis) con OAuth. **Corrección (Fase 2):** según el historial oficial de revisiones, desde el 2/11/2026 los proyectos sin verificar **ya no están limitados a subir en privado**, y el valor por defecto es público. El sistema fijará siempre `privacyStatus: private` de forma explícita, y tú publicarás en YouTube Studio tras aprobar el vídeo.

---

## 6. Limitaciones reales

1. **Disco — ✅ RESUELTO (2026-11-30):** el usuario liberó espacio; C: tiene ahora 140,5 GB libres (verificado con `check_environment.py`). Situación original: 7,6 GB libres. Entre herramientas y modelos se necesitan unos 2 GB, y cada proyecto ocupa de 5 a 15 GB (material original, audio WAV, intermedios y exportación). Se recomiendan **30 GB o más**. Opciones (todas las decides tú; no he borrado nada): liberar espacio de la sincronización en la nube, revisar las descargas o
   - Usar un disco externo para `projects/` y `exports/`.
2. **Sin GPU:** nada de difusión local. Las imágenes generadas con IA tendrían que venir de servicios externos con cuotas gratuitas limitadas, o reducirse al mínimo. La identidad visual tendrá que basarse en **archivo libre + motion graphics hechos con código**.
3. **8 GB de RAM:** solo modelos pequeños, y un proceso pesado cada vez (no transcribir y renderizar a la vez).
4. **Tiempo de render (estimado, sin verificar):** un documental de 10 minutos en 1080p con libx264 podría tardar de 15 a 40 minutos en esta CPU, o menos con QSV. Se medirá en la Fase 7.
5. **Calidad de la voz:** es el punto más débil de un canal sin rostro con presupuesto cero. Piper suena sintético; Kokoro está por probar. Una voz robótica perjudica la retención y aumenta el riesgo de que el canal se considere "contenido inauténtico". Tu propia voz es la alternativa más sólida.
6. **Claude no ve ni escucha el resultado final:** puede verificar duraciones, niveles de sonoridad (LUFS), sincronía de subtítulos y fotogramas extraídos como imagen, pero la aprobación audiovisual final la haces tú.
7. **Autonomía:** Claude trabaja dentro de sesiones o tareas programadas. Una ejecución completamente desatendida de principio a fin no es realista ni conveniente, porque las etapas 15 y 16 requieren tu aprobación.
8. **Límites de uso de Claude Max:** la investigación profunda y los workflows consumen mucha cuota. Conviene reservarlos para las etapas de mayor valor (investigación y verificación).
9. **Monetización:** el YPP exige 1 000 suscriptores y 4 000 horas de reproducción (o 10 M de visualizaciones de Shorts) y una revisión humana. Nada de este sistema garantiza la aprobación.

---

## 7. Arquitectura propuesta

```
youtube-automation-studio/
├── skills/                  # 10 Skills personalizadas (fuente) → se empaquetan en ZIP
├── studio/                  # Paquete Python: el motor
│   ├── project.py           #   crear proyecto, estado, etapas (SQLite)
│   ├── sources.py           #   fuentes y citas
│   ├── assets.py            #   descarga de Commons/Openverse + registro de licencias
│   ├── voice.py             #   TTS (Piper/Kokoro) por segmento
│   ├── audio.py             #   música, ducking, normalización a -14 LUFS
│   ├── edit.py              #   montaje FFmpeg desde storyboard.json
│   ├── subtitles.py         #   SRT/VTT a partir del guion + alineación con Whisper
│   ├── thumbnail.py         #   plantillas de miniaturas con Pillow
│   ├── compliance.py        #   checklist de derechos y políticas antes de publicar
│   └── report.py            #   informe de producción
├── scripts/                 # Puntos de entrada (CLI): check_environment.py ✅, new_project.py…
├── templates/               # Plantillas de guion, storyboard, descripción, licencias
├── library/                 # Recursos reutilizables: música, SFX, fuentes, marca
├── projects/<slug>/         # Un documental = una carpeta autocontenida
│   ├── project.json         #   estado y metadatos
│   ├── research/  script/  storyboard.json  assets/  audio/  subtitles/  build/  export/
│   └── LICENSES.csv         #   origen y licencia de cada recurso
├── analytics/               # Datos de YouTube Analytics e informes
├── dashboard/               # Panel local (Fase 6, si se aprueba)
└── documentation/           # Este informe, manuales de instalación y de uso
```

**Pieza central:** `storyboard.json`. Cada segmento contiene la narración exacta, la duración, la descripción visual, el tipo y la ruta del recurso con su licencia, el prompt (si lo hay), la música y los efectos, la transición y la fuente. El guion, la voz, el montaje, los subtítulos y la auditoría de licencias leen todos ese mismo archivo, así que no puede haber desincronización entre etapas.

**Orquestación:** `production-manager` lee `project.json`, decide la etapa siguiente y aplica la Skill que corresponde. Las etapas creativas (guion, storyboard) las hace Claude con las Skills; las mecánicas (voz, montaje, subtítulos, exportación) las hace Python de forma determinista. Hay **puertas de aprobación humana** después del guion (etapa 5) y en la entrega (etapa 15).

**Panel (Fase 6):** si se aprueba, un servidor local ligero (Python con mínimas dependencias + SQLite + HTML) que lee las mismas carpetas. Sin frameworks pesados.

---

## 8. Plan de implementación

| Fase | Contenido | Requiere de ti |
|---|---|---|
| 1 ✅ | Auditoría (este informe) + `check_environment.py` | Aprobar las decisiones del §10 |
| 2 | Investigación de nichos con datos reales (WebSearch + deep-research); RPM del mercado hispano con sus limitaciones; 3 propuestas de marca (evaluando "MÁS ALLÁ") | Elegir el nicho y la marca |
| 3 | Arquitectura detallada: esquema de `storyboard.json`, `project.json` y estados | Revisar |
| 4 | Construir las 10 Skills con `skill-creator` (evals incluidos) + ZIP | — |
| 5 | Instalar FFmpeg y los paquetes Python; desarrollar el motor `studio/`; prueba comparativa de voces | Liberar espacio; escuchar las voces |
| 6 | Panel local (si se aprueba) | — |
| 7 | Pruebas de integración con un mini‑documental de 60 s | — |
| 8 | Documental piloto completo | Aprobar el guion |
| 9 | Auditoría de calidad y de cumplimiento | Revisión final |
| 10 | Configurar la API de YouTube (subida en privado) y analítica | Crear el proyecto en Google Cloud |

---

## 9. Presupuesto estimado

| Concepto | Coste |
|---|---|
| Claude Max | Tu suscripción actual (ya pagada; no es un coste nuevo) |
| FFmpeg, Python y sus bibliotecas, Piper/Kokoro, faster‑whisper, Kdenlive, Audacity, GIMP | $0 (código abierto) |
| Wikimedia, Openverse, archivos públicos, Pexels/Pixabay, Biblioteca de audio de YouTube | $0 |
| YouTube Data API / Analytics API, Google Cloud (solo cuota gratuita) | $0 |
| **Total adicional** | **$0** |
| Opcional, no necesario | Disco externo para proyectos (~$40‑60), micrófono USB si narras tú (~$30‑60) |

---

## 10. Decisiones que requieren tu aprobación

1. ~~**Espacio en disco**~~ ✅ Resuelto: 140,5 GB libres en C:.
2. **Instalación del núcleo en la Fase 5:** FFmpeg (winget) + entorno virtual Python con Pillow, numpy, faster-whisper, piper-tts y kokoro-onnx (~1,5 GB con modelos).
3. **Skills oficiales:** ¿instalo `canvas-design` (y opcionalmente `theme-factory` y `algorithmic-art`) desde `anthropics/skills`?
4. **Consolidar 18 → 10 Skills personalizadas.**
5. **Voz:** ¿TTS local (Piper/Kokoro) o tu propia voz? Se puede decidir tras la prueba de voces en la Fase 5.
6. **Claves gratuitas** que solo tú puedes crear: Pexels/Pixabay (cuando haga falta) y el proyecto de Google Cloud (Fase 10).
7. ¿Paso a la **Fase 2** (investigación de nichos)? No requiere instalar nada.
