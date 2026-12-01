# YouTube Automation Studio

Motor **local y gratuito** para producir documentales originales para YouTube en español, con **Claude Code**, Skills personalizadas y herramientas de código abierto. Funciona en un PC modesto **sin GPU** (probado en un i5 de 8 GB de RAM).

De la idea al vídeo final: investigación con fuentes → verificación independiente → guion → storyboard → voz neuronal → montaje animado → subtítulos → miniaturas y SEO → auditoría de derechos y políticas de YouTube. Con **puertas de aprobación humana**: el sistema nunca publica por su cuenta.

## Qué hace

| Etapa | Cómo |
|---|---|
| Investigación y verificación | Skills `youtube-research` y `documentary-fact-checker`: cada afirmación del guion está ligada a una fuente y a un estado (`verified`, `partially`…) |
| Guion | `documentary-scriptwriter`; validador de estructura, ritmo y estilo |
| Voz | **Qwen3-TTS** (Apache-2.0) en CPU, reanudable; respaldo Kokoro/Piper. Conversión de cifras, fechas y siglas a texto pronunciable con concordancia de género |
| Visuales | Fotos de archivo con licencia verificada (Wikimedia Commons), diagramas y mapas animados, y **dibujos animados generados por código** (personaje con esqueleto articulado, boca sincronizada con la voz, mirada, cámara virtual) |
| Audio | Efectos y música **grabados** con licencia libre (Openverse, uisfx) con créditos automáticos, *ducking*, −14 LUFS y revisión de sincronía con Earshot |
| Montaje | FFmpeg: Ken Burns suave, transiciones, rótulos, caché de escenas, exportación 1080p (x264 o Intel QSV) |
| Subtítulos | Texto exacto del guion alineado al audio con faster-whisper |
| Publicación | Miniaturas A/B, capítulos con tiempos reales, créditos de licencias; subida siempre en **privado** |
| Control | QC técnico (9 comprobaciones), auditoría de derechos y de políticas de YouTube, panel web local |

### Dos modalidades

| | `documental` | `dinamico` |
|---|---|---|
| Tono | Serio, investigativo | Entretenimiento con humor sutil (nunca sobre víctimas ni personas reales) |
| Visual | Archivo + diagramas técnicos | Dibujos animados por código |
| Ritmo | Planos de 5–15 s | Planos de 3–8 s, barridos, voz más ágil |
| Final | Conclusión | Conclusión + pregunta para los comentarios |

## Requisitos

- Windows 10/11 · Python 3.12 · FFmpeg 6+ · ~5 GB libres para herramientas y modelos (+5–15 GB por proyecto)
- [Claude Code](https://claude.com/claude-code) para las etapas creativas (investigación, guion, storyboard)
- No necesita GPU ni servicios de pago

## Instalación

```powershell
git clone https://github.com/<tu-usuario>/youtube-automation-studio.git
cd youtube-automation-studio

# 1. FFmpeg
winget install --id Gyan.FFmpeg --exact

# 2. Entorno principal
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

# 3. Voz principal (Qwen3-TTS) en un entorno aislado
python -m venv .venv-qwen
.venv-qwen\Scripts\python -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
.venv-qwen\Scripts\python -m pip install -r requirements-qwen.txt

# 4. Recursos: mapas (y, opcionalmente, voces de respaldo) + música y efectos propios
.venv\Scripts\python scripts\download_assets.py          # añade --kokoro --piper si quieres voces de respaldo
.venv\Scripts\python scripts\make_sfx.py

# 5. Comprobaciones e instalación de las Skills en Claude Code
.venv\Scripts\python scripts\check_environment.py
.venv\Scripts\python scripts\selftest.py
.venv\Scripts\python scripts\install_skills.py
.venv\Scripts\python scripts\install_third_party_skills.py   # GSAP, Earshot, Real SFX, Openverse, Remotion, HyperFrames

# 6. Sonido real con licencia libre (Openverse CC0/CC BY + uisfx CC0)
.venv\Scripts\python -m studio.sfx_library build
.venv\Scripts\python -m studio.sfx_library uisfx %USERPROFILE%\.claude\skills\real-sfx\vendor\node_modules\uisfx\sounds
```

El modelo de Qwen3-TTS (~2,4 GB) se descarga solo la primera vez que generas voz.

## Uso

Abre Claude Code en la carpeta del estudio y pide lo que necesites en lenguaje natural («proponme temas», «crea un proyecto dinámico sobre…», «¿qué sigue?»). La Skill `production-manager` sabe en qué etapa está cada proyecto y aplica la Skill que corresponda.

Comandos del motor:

```powershell
.venv\Scripts\python -m studio all <proyecto>          # voz → mezcla → montaje → subtítulos → QC
.venv\Scripts\python -m studio thumbnail <proyecto>    # miniaturas desde export/thumbnail_spec.json
.venv\Scripts\python scripts\selftest.py               # autopruebas (segundos)
```

Panel local (revisar vídeo, guion, fuentes, licencias; aprobar o rechazar): doble clic en **`abrir-panel.bat`** → `http://127.0.0.1:8765`.

## Estructura

```
config/          channel.yaml: nicho, marca, voz, modalidades, reglas editoriales
skills/          10 Skills de Claude Code (scripts/install_skills.py las instala y genera ZIP)
studio/          motor: voice, tts_worker, audio, graphics, cartoon, edit, subtitles, thumbnail, qc
scripts/         utilidades: check_environment, selftest, download_assets, make_sfx, install_skills, pruebas de voz
dashboard/       panel local (Python estándar + HTML, solo 127.0.0.1)
templates/       ejemplos de project.json, storyboard.json y registers.json
library/         fuentes tipográficas (OFL), referencia de voz, catálogos de música y efectos
documentation/   diseño y decisiones de cada fase del proyecto
projects/        (no versionado) un documental = una carpeta autocontenida
```

## Skills

`production-manager` · `youtube-research` · `documentary-fact-checker` · `documentary-scriptwriter` · `cinematic-storyboard` · `voice-and-audio` · `automated-video-editor` · `thumbnail-and-packaging` · `youtube-compliance` · `youtube-analytics`

De terceros (ver [`third_party/README.md`](third_party/README.md)): **GSAP** (8), **Earshot** y **real-sound**, **Real SFX**, **Openverse SFX**, **Remotion** (14) y **HyperFrames** (9).

## Principios

- **Rigor:** ninguna cifra entra en el guion sin fuente; un verificador independiente revisa la investigación.
- **Derechos:** cada recurso se registra con su licencia real; NC/ND o desconocida → bloqueado.
- **Políticas de YouTube:** contenido original, sin plantillas repetitivas, sin miniaturas engañosas; la declaración de contenido sintético se evalúa en cada vídeo.
- **Control humano:** el guion y el vídeo final requieren aprobación explícita; las subidas son siempre privadas.

## Licencias de terceros

Fuentes IBM Plex (SIL OFL 1.1, `library/fonts/OFL.txt`) · Natural Earth (dominio público, se descarga) · Qwen3-TTS (Apache-2.0) · Kokoro-82M (Apache-2.0) · voces Piper (licencia en cada MODEL_CARD) · FFmpeg (LGPL/GPL, instalado aparte). La música y los efectos de `scripts/make_sfx.py` son síntesis propia (respaldo). `studio/sfx_library.py` descarga grabaciones reales de Openverse (CC0 / CC BY / dominio público; cada una con su atribución en el catálogo) e importa sonidos de interfaz de [uisfx](https://uisfx.com) (CC0). Revisión de audio local con [Earshot](https://github.com/Leonxlnx/earshot) (MIT).

El código de este repositorio no tiene licencia de uso abierta: todos los derechos reservados.
