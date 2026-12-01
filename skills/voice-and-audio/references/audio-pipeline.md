# Cadena de audio

## Niveles objetivo
| Elemento | Nivel |
|---|---|
| Voz (por segmento, antes de mezclar) | −16 LUFS, True Peak −1,5 dBTP |
| Música bajo la voz | 18–22 dB por debajo de la voz (ducking) |
| Música sin voz (transiciones) | −20 LUFS aprox. |
| Mezcla final | **−14 LUFS integrados**, TP ≤ −1 dBTP, 48 kHz, AAC 320 kbps en el MP4 |

## Filtros FFmpeg de referencia
- Normalizar la voz: `loudnorm=I=-16:TP=-1.5:LRA=11`
- Limpiar la voz humana: `highpass=f=80,afftdn=nf=-25,acompressor=threshold=-18dB:ratio=3:attack=5:release=80`
- Ducking de la música con la voz: `[music][voice]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[ducked]`
- Final en dos pasadas: primero medir con `loudnorm=I=-14:TP=-1:print_format=json`, luego aplicar con los valores `measured_*` (normalización lineal y precisa).
- Silencios entre segmentos: 0,25–0,6 s (más largos tras una revelación).

## Grabación con voz humana (si el usuario narra)
- Habitación con muebles y cortinas (menos eco); micrófono a 15–20 cm, ligeramente de lado.
- Un archivo por segmento (`S01.wav`), 48 kHz, 24 bits, mono.
- 2 segundos de silencio al principio (sirven para el perfil de ruido).
- Si te equivocas, repite la frase entera, no media.
- Audacity (gratuito) basta; la limpieza la aplica el motor.
