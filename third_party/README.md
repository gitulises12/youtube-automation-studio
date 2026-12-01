# Skills de terceros

El estudio usa también estas Skills de Claude Code. Las que tienen licencia MIT van incluidas aquí, sin cambios
salvo lo indicado y con su archivo `LICENSE-*`. Las que no traen licencia de redistribución **no se copian**: el
instalador las descarga de su repositorio oficial en el commit revisado.

| Skill | Autor / repositorio | Licencia | En este repo |
|---|---|---|---|
| gsap-core, gsap-timeline, gsap-plugins, gsap-utils, gsap-performance, gsap-scrolltrigger, gsap-react, gsap-frameworks | GreenSock · [greensock/gsap-skills](https://github.com/greensock/gsap-skills) `aed9cfd` | MIT | sí |
| earshot, real-sound | Leon Lin · [Leonxlnx/earshot](https://github.com/Leonxlnx/earshot) `7a7f7c5` | MIT | sí |
| openverse-sfx | Varnan-Tech · [Varnan-Tech/opendirectory](https://github.com/Varnan-Tech/opendirectory) `caac7cd` | MIT | sí |
| real-sfx | Alexander Korbanov · [Clipwing/skills](https://github.com/Clipwing/skills) `edbefcb` | sin archivo LICENSE (el README dice MIT; sonidos uisfx CC0) | no: se descarga |
| remotion-* (14) | [remotion-dev/skills](https://github.com/remotion-dev/skills) `10b5cd0` | sin archivo LICENSE | no: se descarga |
| hyperframes, media-use, … (9) | HeyGen · [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) `571d5c1` | Apache-2.0 | no: se descarga |

Instalación de todas: `.venv\Scripts\python scripts\install_third_party_skills.py`

Cambio local: en `real-sfx/SKILL.md` el instalador entrecomilla la descripción (YAML válido).

Las reglas de `CLAUDE.md` del estudio tienen prioridad sobre las de estas Skills (sin créditos de pago, sin
`earshot llm`, sin copiar vídeos ajenos).
