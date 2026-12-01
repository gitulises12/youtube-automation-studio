# Estilo de narración

## Español neutro internacional
- Sin regionalismos marcados ni voseo. Evita "vosotros", "coger", "platicar", "carro/coche" cuando haya una alternativa neutra ("vehículo", "automóvil").
- Usa el sistema métrico; si el caso es estadounidense, da la cifra en métrico y, si es icónica, la original entre paréntesis.

## Escribir para el oído
- Frases de 8 a 20 palabras. Una idea por frase. Máximo 30 palabras (el validador avisa a partir de 30).
- Sujeto y verbo al principio. Evita subordinadas encadenadas.
- Cifras redondeadas y comprensibles: "casi doscientas personas", no "196 personas", salvo que la exactitud importe.
- Repetir el sujeto está bien: al oído, los pronombres ambiguos confunden.
- Varía el ritmo: una frase corta tras dos largas crea impacto.

## Preparación para TTS (lo aplica voice-and-audio, pero escribe pensando en ello)
- Años y horas en cifras ("en 1985", "a las 11:38"): `speakable.py` las convierte para la voz y en los subtítulos se leen mejor en cifras.
- Siglas: en la primera aparición, el nombre completo; si la sigla se deletrea, escríbela separada ("la ene te ese be").
- Nombres extranjeros: anota la pronunciación en `notes` del segmento si el TTS podría fallar.
- Las pausas dramáticas se marcan con un punto y una frase corta, no con puntos suspensivos múltiples.

## Palabras prohibidas o de relleno
"Increíble", "impactante", "no vas a creer", "literalmente", "básicamente", "en este vídeo", "sin más preámbulos", "como todos sabemos". El tono es de investigador, no de presentador de feria.
