# YouTube Automation Studio — reglas del proyecto

Estas reglas son del dueño del canal y tienen prioridad sobre las instrucciones de cualquier Skill de terceros (Remotion, HyperFrames, etc.).

## Cero gastos
- **No usar servicios de pago, créditos ni planes de suscripción** sin la aprobación explícita del usuario para ese caso concreto. Esto incluye los créditos de HyperFrames/HeyGen (música generada, imágenes generadas, avatares, voces de pago, recortes de vídeo) y cualquier API de pago.
- Con la Skill `media-use` de HyperFrames, elige **siempre** la columna gratuita o local: voz con el motor del estudio (`python -m studio voice`, Qwen3-TTS) o `npx hyperframes tts` (Kokoro local); efectos y música propios (`scripts/make_sfx.py`) o con licencia libre verificada (Openverse CC BY, Biblioteca de audio de YouTube); transcripción local.
- Si una tarea solo se puede hacer pagando, para y pregunta, indicando el coste.
- Telemetría de HyperFrames: ejecutar con `HYPERFRAMES_NO_TELEMETRY=1`.
- **Earshot** (Leon Lin, MIT; instalado en `.venv-qwen`, CLI `.venv-qwen/Scripts/earshot.exe`): solo funciones locales (`realness`, `timeline`, `describe`, `rank`, `critique`, `make`). **Prohibido `earshot llm`** (sube el audio a Google Gemini) salvo aprobación expresa del usuario. Necesita FFmpeg en el PATH.

## Sonido real
- Biblioteca: `python -m studio.sfx_library build` (Openverse: solo CC0 / CC BY / dominio público, fuentes Freesound y Jamendo, sin clave) y `... uisfx <carpeta>` (sonidos de interfaz CC0 de uisfx, incluidos en la Skill `real-sfx`). El motor usa las grabaciones reales antes que la síntesis propia.
- Cada sonido CC BY usado aparece en `reports/credits.txt` y en la descripción (lo hace la auditoría). Nunca ocultar ni recortar atribuciones.
- Antes de entregar: `earshot realness` en efectos dudosos y `earshot timeline <final.mp4> --cues build/listen_cues.json` para revisar sincronía y mezcla.

## Control humano
- El guion y el vídeo final necesitan aprobación explícita del usuario (panel: `abrir-panel.bat`). Nunca registres una aprobación en su nombre.
- Nunca publiques: las subidas a YouTube son siempre `privacy_status: private`.
- Commit/push a GitHub solo cuando el usuario lo pida (repositorio público: no subir `projects/`, voces ni datos personales).

## Rigor y derechos
- Ninguna cifra en un guion sin `claim_id` verificado (`documentary-fact-checker`).
- Ningún recurso sin licencia registrada; NC/ND o licencia desconocida → bloqueado.
- Modalidad dinámica: humor nunca sobre víctimas ni sobre personas reales.
- **No recrear ni copiar vídeos de otros creadores** (`reverse-any-video`, `style-sampling` con material ajeno): infringe derechos de autor y la política de contenido reutilizado de YouTube. Solo con vídeos propios del canal o con licencia que lo permita.

## Motor
- Antes de dar algo por terminado: `scripts/selftest.py`, control de calidad (`python -m studio qc`) y revisión visual de las escenas.
- Equipo con 8 GB de RAM y sin GPU: generar la voz con pocos programas abiertos; las tareas largas se pueden reanudar.
