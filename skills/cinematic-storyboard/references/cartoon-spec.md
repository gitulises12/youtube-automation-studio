# Modalidad dinámica: dibujos animados por código (`studio/cartoon.py`)

Todo se dibuja con código: estilo plano con contorno oscuro, personaje original del canal y licencia `own`, sin IA ni GPU. Rendimiento medido en este equipo: unos 150–190 ms por fotograma (un plano de 5 s tarda unos 25 s).

## Personaje «Raíz» (el inspector del canal)
Casco ámbar con «CR», chaleco de seguridad y portapapeles. Es el guía: reacciona, señala y comenta. **No representa a ninguna persona real.**
- `pose`: idle (portapapeles), point (señala hacia `face`), shrug (encogerse de hombros), think (mano en la barbilla), shock (brazos arriba), explain (manos delante, gesticulando), wave (saluda)
- **`keys`** (recomendado): animación dentro del plano: `[{"t": 0, "pose": "think", "expr": "worried", "look": [0.8, -0.6]}, {"t": 2.4, "pose": "point", "expr": "happy"}]`. Cada cambio de pose se interpola en 0,35 s (los brazos tienen hombro, codo y mano). Sincroniza las claves con la frase de la narración: cuando el narrador menciona el objeto, el personaje lo señala.
- `look` [x, y] (−1…1): hacia dónde miran las pupilas; apúntalo al objeto del que se habla.
- Al hablar (boca sincronizada), las manos gesticulan y la cabeza asiente levemente en las poses idle/explain/shrug. Entra **caminando** si `enter` es true.
- `expr`: neutral, happy, worried, shock, smug
- `x`, `y` (0–1, posición de los pies), `scale` (1 ≈ 360 px), `face` (1 mira a la derecha, −1 a la izquierda), `enter` (entra deslizándose)
- `talk` (por defecto true): **la boca se sincroniza automáticamente con la voz del segmento**, según el volumen por fotograma. Pon `false` si el personaje no es quien narra.
- `who`: inspector (por defecto), kid, adult, elder: variantes para escenas de varias generaciones.

## Escena: `{"type": "cartoon", "generator": {"kind": "cartoon_scene", "params": {...}}}`
- `bg`: sky, canyon, valley, night, lab (pizarra), plain (amarillo), home (salón), classroom (aula)
- `character`: dict del personaje, o se omite
- `props`: lista de objetos. Comunes: `x`, `y`, `scale`, `anim` (pop, bob, shake, drive, sink, rise), `delay`, `layer` (back/front)
  - `dam` {face: happy|worried, cracks, leak, breach} · `water` {level: 0.8 o [0.3, 0.9], w, dur}
  - `bulldozer` · `clock` {time: [11, 57]} · `doc` {title, stamp} · `money` · `house` · `sign` {text}
  - `arrow` {dir: 1|-1} · `check` · `cross` · `magnifier` · `crack` · `rock` {cracks} (las grietas, siempre sobre roca, no sobre hierba)
  - `person` {who: kid|adult|elder, pose, expr, face}: personajes secundarios que no hablan
  - `phone` {screen} · `book` {title, color} · `encyclopedia` {n} · `map` · `laptop` {screen} · `robot` · `chat` {text, user}
  - `chain` {n, labels, highlight, step}: eslabones que se unen uno a uno (la «cadena de causas», identidad del canal) · `cake` {candles, label} · `globe` (gira) · `crt` {screen} (ordenador antiguo) · `landline` {ring} · `baby` {phone}
- `bubble`: {text, x, y, delay}: bocadillo del personaje (frases cortas, ≤12 palabras)
- `caption`: "texto con *énfasis*" o {text, pos: top|bottom}: texto cinético, palabra a palabra
- `camera`: cámara virtual. Por defecto, acercamiento suave `{"zoom": [1.0, 1.045]}`. Opciones: `focus` [x, y] (hacia dónde se acerca), `shake` [t0, duración, amplitud_px] para impactos (rotura, golpe), `false` para cámara fija.
- Las nubes se desplazan solas en los fondos de cielo (sky, canyon, valley).

## Otros generadores
- `kinetic_text` {lines: ["¿Fue un terremoto?", "*NO.*"], bg}: líneas que entran con rebote; `*línea*` en rojo
- `question_card` {question, sub}: tarjeta final con la pregunta para los comentarios

## Ritmo y sonido
- Plano cada 3–6 s; alterna escenas con personaje y sin él; usa `whip` (barrido) entre bloques y `cut` dentro de un bloque.
- Efectos (`audio.sfx`): `pop` cuando aparece un objeto, `whoosh` con los `whip`, `ding` en los datos sorprendentes, `tick` en las cuentas atrás, `thud`/`rumble` en el impacto, `boing` solo en momentos cómicos. Uno o dos por plano como mucho.
- Música: `playful` en los bloques ligeros; `investigation` o ninguna en el clímax; **nunca música alegre ni efectos cómicos al hablar de víctimas** (ahí, `bg: night` o un diagrama sobrio).

## Coherencia
- La presa con cara (`face`) solo en tono ligero; en el clímax y las consecuencias, sin cara.
- Los datos técnicos siguen apoyándose en `dam_section` o en gráficos: el dibujo animado entretiene, el diagrama explica.
