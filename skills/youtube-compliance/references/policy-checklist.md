# Lista de verificación de políticas (revisada el 2026-11-30)

Fuentes oficiales (vuelve a comprobarlas si han pasado más de 6 meses: las políticas cambian):
- Monetización / contenido inauténtico: https://support.google.com/youtube/answer/1311392
- Spam y prácticas engañosas: https://support.google.com/youtube/answer/2801973
- Contenido alterado o sintético: https://support.google.com/youtube/answer/14328491
- Pautas para anunciantes: https://support.google.com/youtube/answer/6162278
- Licencias en Commons: https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia/licenses

## A. Contenido inauténtico y reutilizado (YPP)
1. ¿El guion tiene tesis, análisis y fuentes propias (no es un resumen genérico)?
2. ¿Hay una narrativa con arco, y no un pase de imágenes con texto o voz?
3. ¿La estructura y el enfoque se distinguen de los vídeos anteriores del canal (no es la misma plantilla con otro tema)?
4. ¿El material ajeno lleva comentario y edición sustanciales? (Tener permiso no basta.)
5. ¿Los temas de pérdida o violencia sirven a una narrativa coherente y no al impacto?
6. ¿Ninguna voz o personaje IA se presenta como experto humano (médico, abogado, asesor financiero)?
7. ¿La cadencia es moderada (sin subidas masivas)?

## B. Metadatos y spam
8. ¿Título y miniatura coinciden con lo que muestra el vídeo?
9. ¿La miniatura no tiene violencia gráfica, cadáveres ni palabrotas?
10. ¿Las etiquetas y la descripción son relevantes, sin listas de palabras clave de relleno?

## C. Declaración de contenido sintético
| Situación | ¿Declarar? |
|---|---|
| IA usada para guion, investigación, título, miniatura o infografías | No |
| Narración con voz TTS genérica | No |
| Ilustraciones claramente irreales o estilizadas | No |
| Imagen o vídeo IA **realista** de un suceso, lugar o persona real | **Sí** |
| Alterar material real para que parezca mostrar algo que no ocurrió | **Sí** (y en general, no hacerlo) |
11. Decisión: {sí/no} y motivo.

## D. Anunciantes
12. Tragedias: ¿se habla de las pérdidas sin explotarlas ni recrearse en detalles gráficos?
13. ¿Las escenas o imágenes de muerte y heridas están ausentes, o contextualizadas y difuminadas?
14. ¿Sin palabrotas en el título, la miniatura y los primeros segundos?

## E. Licencias y créditos
15. ¿Todos los créditos CC BY/BY-SA están en la descripción (autor, licencia con enlace, cambios)?
16. ¿La NASA y otros organismos aparecen citados como fuente, sin usar sus logos como respaldo?
17. ¿Las pistas CC de la Biblioteca de audio están atribuidas?
18. ¿El material de Pexels o Pixabay no muestra personas identificables en contexto negativo ni marcas visibles?

## E2. Modalidad dinámica (solo si `mode = dinamico`)
- ¿Ningún segmento con `"humor": true` trata de víctimas, muertes, heridos o personas desplazadas?
- ¿Los segmentos sobre víctimas usan tono serio, sin música alegre ni efectos cómicos?
- ¿Ningún chiste ridiculiza a una persona real identificable?
- ¿Ningún chiste altera o exagera un dato verificado?
- ¿La pregunta final invita a opinar, sin pedir interacción vacía ("comenta y suscríbete")?

## F. Subida
19. ¿`privacy_status` = "private" en metadata.json? (El valor por defecto de la API es público desde el 2/11/2026.)
