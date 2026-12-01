# Modalidad DINÁMICA: guion de entretenimiento con rigor

El mismo rigor que el documental (todas las cifras con `claim_ids`, las mismas formulaciones verificadas), pero contado para entretener: más ritmo, más complicidad con el espectador y humor sutil.

## Diferencias con la modalidad documental
| | Documental | Dinámico |
|---|---|---|
| Segmento | 5–15 s | **3–8 s** (una idea, un plano) |
| Frases | 8–20 palabras | **5–14 palabras**; muchas frases cortas |
| Persona | Narrador impersonal | Narrador cómplice: «tú», preguntas retóricas, comentarios al margen |
| Visual | Archivo y diagramas | Dibujos animados (`cartoon_scene`), texto cinético y diagramas simplificados |
| Final | Conclusión | Conclusión + **pregunta para los comentarios** (`part: pregunta`) |
| Duración | 8–15 min | 6–12 min (el ritmo rápido condensa) |

## Humor: reglas
**De qué sí:**
- Ironía sobre decisiones y burocracia: «El criterio decía treinta centímetros al día. El criterio, claramente, no tenía prisa. El embalse sí».
- Personificar objetos: la presa «sudando», el informe de 1969 «gritando desde un cajón».
- Contrastes y anticlímax: «Plan A: taponar el agujero con dos bulldozers. Plan B: … no había plan B».
- Comentarios al margen del narrador: «(spoiler: no fue buena señal)».
- Exageración evidente y comparaciones cotidianas: «Un agujero del tamaño de… bueno, de una presa».

**De qué nunca:**
- **Víctimas, muertes, heridos, personas que perdieron su casa.** Cuando el guion llega ahí, el tono se vuelve **serio y breve**, sin efectos cómicos ni música alegre. El contraste aporta respeto, y además protege la monetización (la política de contenido «perturbador» y las pautas para anunciantes).
- Personas reales con nombre: no se ridiculiza a nadie identificable (riesgo de difamación). El humor apunta al sistema, no a individuos.
- Burlas de países, acentos o grupos.
- Chistes que cambien un hecho. Si una broma necesita exagerar un dato, se descarta.
- Más de un chiste cada ~30 s. Es humor sutil, no un monólogo.

**Marca los chistes** en el segmento con `"humor": true`. La auditoría de cumplimiento revisa uno por uno que ninguno toque a las víctimas.

## Estructura recomendada (6–12 min)
1. **Gancho cómplice (≤20 s):** la contradicción central con un giro de humor. «En 1976, en Idaho, una presa nueva se rompió el primer día que la llenaron. Lo raro no es eso. Lo raro es que llevaba siete años avisando».
2. **Presentación del «personaje»** (la obra, el lugar), con personificación.
3. **Desarrollo en eslabones**, cada uno con su «momento ajá» (dato sorprendente + `ding`).
4. **Giro / mito desmontado:** «¿Fue un terremoto? No.» (`kinetic_text`).
5. **Clímax:** el humor se retira. Ritmo de cuenta atrás y tensión real.
6. **Consecuencias:** serias y breves.
7. **Cierre:** la respuesta en una frase memorable.
8. **Pregunta final (`question_card`):** abierta, que invite a opinar o a imaginarse en la situación, no a contestar sí o no por obligación. Buenas: «Si hubieras visto el agua turbia a las siete de la mañana, ¿habrías dado la alarma… o habrías esperado a estar seguro?». Malas: «¿Te gustó el vídeo?», «Comenta y suscríbete».

## Comprobación
`script_tools.py check` sigue valiendo. Además, en esta modalidad el validador avisa si hay segmentos de más de 9 s o si falta la pregunta final.
