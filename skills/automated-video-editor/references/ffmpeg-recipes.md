# Recetas de montaje

> [V] = verificado en este equipo (i5‑8250U, FFmpeg 9.1) con el proyecto de prueba de la Fase 5. El motor (`studio/edit.py`) ya las implementa; esto sirve para depurar o hacer ajustes manuales.

## Codificación [V]
- Intermedios: `-c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p -r 30 -video_track_timescale 15360` (todos iguales, para poder concatenar sin recodificar).
- Final x264: `-preset medium -crf 19 -profile:v high`.
- Final Intel QSV (`--qsv`): `-vf format=nv12 -c:v h264_qsv -global_quality 21`. 10 s de 1080p en 2,4 s, frente a 6,3 s con libx264 medium.
- Rendimiento medido: montaje completo ≈ 3× la duración del vídeo (44 s → 132 s). Un documental de 12 min ≈ 35–40 min.

## Ken Burns [V] — con Pillow, no con zoompan
`zoompan` redondea a píxeles enteros y produce un temblor visible. El motor recorta con caja flotante: `Image.resize((1920,1080), box=(x0,y0,x1,y1))` sobre la imagen compuesta a 2880 px, y canaliza los fotogramas a FFmpeg. Movimientos: `ken_burns_in`, `ken_burns_out`, `pan_left`, `pan_right`, `static`, con suavizado smoothstep.

## Imagen o vídeo de otra proporción → 16:9 [V]
- Imagen: fondo de la misma imagen desenfocado (GaussianBlur 40, brillo 45 %) con la imagen completa al 94 %.
- Vídeo:
```
[0:v]split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=30,eq=brightness=-0.25[bg];[b]scale=-2:1015[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2
```
- `visual.crop: [izq, arriba, der, abajo]` (relativos) elimina bordes de escaneo antes de componer [V].

## Rótulos [V]
Se generan como PNG transparentes con Pillow (`graphics.render_overlay`) y se superponen con fundido. Así se evita escapar texto en `drawtext` (los dos puntos, comillas y acentos dan problemas):
```
[1:v]format=rgba,fade=t=in:st=0.3:d=0.4:alpha=1,fade=t=out:st={dur-0.7}:d=0.4:alpha=1[ov];[0:v][ov]overlay=0:0:shortest=1
```

## Transiciones [V]
- `crossfade`: `xfade=transition=fade:duration=0.5:offset={suma de duraciones previas}`. El clip saliente se alarga 0,5 s para que la duración total no cambie (verificado: 43,72 s esperados = 43,72 s reales).
- `dip_to_black`: `fade=t=out` al final del clip y `fade=t=in` al principio del siguiente (0,45 s cada uno).
- `whip`: todavía se trata como corte.

## Concatenar [V]
`ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4` (clips con parámetros idénticos).

## Audio [V]
- Ducking: `[m][v]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=450:makeup=1`.
- Normalización en 2 pasadas a −14 LUFS (`loudnorm ... linear=true`). Medido en la prueba: −14,5 LUFS, TP −4,0 dBTP.

## Control [V]
`blackdetect=d=0.5:pix_th=0.10`, `silencedetect=n=-50dB:d=2`, y un fotograma cada 30 s (`fps=1/30`).

## Vídeo de archivo .ogv (Commons) [V]
FFmpeg lo decodifica directamente; no hace falta convertirlo antes.
