"""Etapa 10: montaje desde storyboard.json.

1. Un clip por segmento en build/clips/ con la duración real de la voz (build/timeline.json).
   - archive_image: Ken Burns suave con Pillow (subpíxel; sin el temblor de zoompan)
   - archive_video: recorte/bucle, encuadre 16:9 (fondo desenfocado si la proporción no encaja)
   - map/timeline/chart/diagram/title_card con generator: studio.graphics
   - overlay: rótulo PNG con fundido
2. Transiciones: tramos unidos por 'crossfade' (fundido) o 'whip' (barrido lateral, modalidad dinámica) se unen con xfade; 'dip_to_black' con fundidos a negro;
   el resto, corte. Los tramos se concatenan sin recodificar.
3. Se une con audio/mix.wav y se exporta export/final.mp4.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

from . import graphics
from .common import FPS, H, PALETTE, W, Project, build_timeline, duration, probe, run_ffmpeg, tool

#: Súbela cuando cambie el aspecto de los clips (generadores, Ken Burns, rótulos) para invalidar la caché.
VISUAL_VERSION = 4
XFADE = 0.5   # s de fundido cruzado
#: transiciones que solapan clips: tipo de xfade y duración (whip = barrido rápido de la modalidad dinámica)
OVERLAP = {"crossfade": ("fade", XFADE), "whip": ("slideleft", 0.3)}
DIP = 0.45    # s de fundido a negro (cada lado)
INTERMEDIATE = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                "-r", str(FPS), "-video_track_timescale", "15360"]
FINAL = {
    "x264": ["-c:v", "libx264", "-preset", "medium", "-crf", "19", "-profile:v", "high", "-pix_fmt", "yuv420p"],
    "qsv": ["-vf", "format=nv12", "-c:v", "h264_qsv", "-global_quality", "21", "-profile:v", "high"],
}
MOTIONS = ("ken_burns_in", "ken_burns_out", "pan_left", "pan_right")


# ── Imágenes: composición 16:9 y Ken Burns ─────────────────────────────────────

def compose_16x9(path: Path, work_w: int = 2880, crop: list | None = None) -> Image.Image:
    """Ajusta cualquier imagen a 16:9. Si la proporción difiere >15 %, fondo desenfocado + imagen completa.
    crop = [izq, arriba, der, abajo] relativos, para quitar bordes de escaneo antes de componer."""
    src = Image.open(path).convert("RGB")
    if crop:
        l, t, r, b = crop
        src = src.crop((int(l * src.width), int(t * src.height), int(r * src.width), int(b * src.height)))
    work_h = round(work_w * 9 / 16)
    ar, target = src.width / src.height, 16 / 9
    if abs(ar - target) / target <= 0.15:
        scale = max(work_w / src.width, work_h / src.height)
        im = src.resize((round(src.width * scale), round(src.height * scale)), Image.LANCZOS)
        left, top = (im.width - work_w) // 2, (im.height - work_h) // 2
        return im.crop((left, top, left + work_w, top + work_h))
    bg_scale = max(work_w / src.width, work_h / src.height)
    bg = src.resize((round(src.width * bg_scale), round(src.height * bg_scale)), Image.BILINEAR)
    bg = bg.crop(((bg.width - work_w) // 2, (bg.height - work_h) // 2,
                  (bg.width - work_w) // 2 + work_w, (bg.height - work_h) // 2 + work_h))
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(40))).enhance(0.45)
    fg_scale = min(work_w * 0.94 / src.width, work_h * 0.94 / src.height)
    fg = src.resize((round(src.width * fg_scale), round(src.height * fg_scale)), Image.LANCZOS)
    bg.paste(fg, ((work_w - fg.width) // 2, (work_h - fg.height) // 2))
    return bg


def ken_burns_box(motion: str, p: float, iw: int, ih: int, zoom: float = 1.12):
    """Caja de recorte (float) para el progreso p∈[0,1]. Movimiento lineal-suavizado."""
    p = p * p * (3 - 2 * p)  # smoothstep
    if motion == "ken_burns_out":
        z = zoom - (zoom - 1) * p
        cx, cy = iw / 2, ih / 2
    elif motion in ("pan_left", "pan_right"):
        z = 1.1
        span = iw - iw / z
        cx = iw / 2 + (span / 2) * ((1 - 2 * p) if motion == "pan_left" else (2 * p - 1))
        cy = ih / 2
    elif motion == "static":
        z, cx, cy = 1.0, iw / 2, ih / 2
    else:  # ken_burns_in
        z = 1 + (zoom - 1) * p
        cx, cy = iw / 2, ih / 2
    w, h = iw / z, ih / z
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


class FrameWriter:
    def __init__(self, out: Path):
        out.parent.mkdir(parents=True, exist_ok=True)
        self.proc = subprocess.Popen([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
                                      "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                      *INTERMEDIATE, str(out)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    def write(self, img: Image.Image):
        self.proc.stdin.write(img.tobytes())

    def close(self):
        self.proc.stdin.close()
        if self.proc.wait() != 0:
            raise RuntimeError(self.proc.stderr.read().decode(errors="replace")[-800:])


def overlay_alpha(t: float, dur: float) -> float:
    return max(0.0, min(1.0, (t - 0.3) / 0.4, (dur - 0.3 - t) / 0.4))


def image_clip(img_path: Path, motion: str, dur: float, out: Path, overlay: Image.Image | None,
               crop: list | None = None):
    base = compose_16x9(img_path, crop=crop)
    n = max(1, round(dur * FPS))
    fw = FrameWriter(out)
    for i in range(n):
        box = ken_burns_box(motion, i / max(1, n - 1), base.width, base.height)
        frame = base.resize((W, H), Image.BILINEAR, box=box)
        if overlay is not None:
            a = overlay_alpha(i / FPS, dur)
            if a > 0:
                ov = overlay
                if a < 1:
                    ov = overlay.copy()
                    ov.putalpha(Image.eval(overlay.getchannel("A"), lambda v, a=a: int(v * a)))
                frame = frame.convert("RGBA")
                frame.alpha_composite(ov)
                frame = frame.convert("RGB")
        fw.write(frame)
    fw.close()


def video_clip(src: Path, start: float, dur: float, out: Path, overlay_png: Path | None):
    info = probe(src)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    ar = int(v["width"]) / int(v["height"])
    src_dur = float(info["format"].get("duration", 0) or 0)
    loop = ["-stream_loop", "-1"] if src_dur and src_dur - start < dur else []
    if abs(ar - 16 / 9) / (16 / 9) <= 0.15:
        chain = f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS}[v]"
    else:
        chain = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                 f"boxblur=30,eq=brightness=-0.25[bg];[b]scale=-2:{int(H * 0.94)}[fg];"
                 f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={FPS}[v]")
    inputs = [*loop, "-ss", f"{start:.3f}", "-i", src]
    if overlay_png:
        inputs += ["-loop", "1", "-i", overlay_png]
        chain += (f";[1:v]format=rgba,fade=t=in:st=0.3:d=0.4:alpha=1,"
                  f"fade=t=out:st={max(0.5, dur - 0.7):.3f}:d=0.4:alpha=1[ov];[v][ov]overlay=0:0:shortest=1[v2]")
        vout = "[v2]"
    else:
        vout = "[v]"
    run_ffmpeg([*inputs, "-filter_complex", chain, "-map", vout, "-t", f"{dur:.3f}", "-an", *INTERMEDIATE, out])


def apply_dips(clip: Path, dur: float, fade_in: bool, fade_out: bool) -> Path:
    if not (fade_in or fade_out):
        return clip
    filters = []
    if fade_in:
        filters.append(f"fade=t=in:st=0:d={DIP}")
    if fade_out:
        filters.append(f"fade=t=out:st={dur - DIP:.3f}:d={DIP}")
    out = clip.with_name(clip.stem + "_dip.mp4")
    run_ffmpeg(["-i", clip, "-vf", ",".join(filters), "-an", *INTERMEDIATE, out])
    return out


# ── Montaje ────────────────────────────────────────────────────────────────────

def mouth_envelope(wav: Path, dur: float) -> list[float]:
    """Apertura de boca 0–1 por fotograma a partir del volumen (RMS) de la voz del segmento.
    Ataque rápido y caída suave para que no parpadee; silencio → boca cerrada."""
    import numpy as np
    import soundfile as sf
    n = max(1, round(dur * FPS))
    if not wav.exists():
        return []
    data, sr = sf.read(str(wav), dtype="float32", always_2d=False)
    if data.ndim > 1:
        data = data.mean(axis=1)
    hop = sr // FPS
    rms = np.array([np.sqrt(np.mean(data[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(data) else 0.0
                    for i in range(n)])
    ref = np.percentile(rms[rms > 0], 90) if np.any(rms > 0) else 1.0
    env, prev = [], 0.0
    for v in np.clip(rms / max(ref, 1e-6), 0, 1.2):
        v = 0.0 if v < 0.12 else float(v)
        prev = v if v > prev else prev * 0.55 + v * 0.45  # ataque inmediato, cierre suave
        env.append(round(min(1.0, prev), 3))
    return env


def make_clip(project: Project, seg: dict, dur: float, out: Path, assets: dict) -> Path:
    v = seg.get("visual") or {}
    vtype = v.get("type")
    gen = v.get("generator")
    ov_png = None
    if v.get("overlay", {}).get("text"):
        ov_png = graphics.render_overlay(v["overlay"], project.path("build", "overlays", f"{seg['id']}.png"))
    if gen:
        params = dict(gen.get("params", {}))
        if gen["kind"] == "cartoon_scene" and params.get("character"):
            params["_mouth"] = mouth_envelope(project.path("audio", "voice", f"{seg['id']}.wav"), dur)
        graphics.render(gen["kind"], params, dur, out, INTERMEDIATE)
        if ov_png:
            tmp = out.with_name(out.stem + "_ov.mp4")
            run_ffmpeg(["-i", out, "-loop", "1", "-i", ov_png, "-filter_complex",
                        f"[1:v]format=rgba,fade=t=in:st=0.3:d=0.4:alpha=1,fade=t=out:st={max(0.5, dur - 0.7):.3f}"
                        f":d=0.4:alpha=1[ov];[0:v][ov]overlay=0:0:shortest=1", "-an", *INTERMEDIATE, tmp])
            tmp.replace(out)
        return out
    if vtype == "title_card":
        text = (v.get("overlay") or {}).get("text") or v.get("description", "")
        return graphics.render("title_card", {"text": text}, dur, out, INTERMEDIATE)
    ids = v.get("asset_ids") or []
    if not ids:
        raise ValueError(f"{seg['id']}: visual '{vtype}' sin generator ni asset_ids")
    asset = assets.get(ids[0])
    if not asset:
        raise ValueError(f"{seg['id']}: recurso {ids[0]} sin registro de licencia")
    src = project.path(asset["path"])
    if not src.exists():
        raise FileNotFoundError(f"{seg['id']}: no existe {src}")
    is_video = (probe(src)["streams"][0].get("codec_type") == "video"
                and float(probe(src)["format"].get("duration", 0) or 0) > 1)
    if is_video and not src.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"):
        video_clip(src, float(v.get("in", 0)), dur, out, ov_png)
    else:
        overlay_img = Image.open(ov_png).convert("RGBA") if ov_png else None
        motion = v.get("motion") or "ken_burns_in"
        image_clip(src, motion if motion in MOTIONS + ("static",) else "ken_burns_in", dur, out, overlay_img,
                   v.get("crop"))
    return out


def run(project: Project, encoder: str = "x264", only_clips: bool = False) -> Path:
    meta = project.meta
    if not meta.get("test") and (meta.get("approvals", {}).get("script") or {}).get("decision") != "approved":
        raise PermissionError("El guion no tiene aprobación humana (approvals.script). "
                              "Montar un guion que puede cambiar es trabajo perdido; pide la aprobación primero.")
    timeline = build_timeline(project)
    segs = {s["id"]: s for s in project.segments}
    assets = project.assets
    clips_dir = project.path("build", "clips")
    clips_dir.mkdir(parents=True, exist_ok=True)

    # 1) clips (la duración incluye el solape si el siguiente entra en fundido cruzado)
    clips = []
    prev_t = "cut"
    for i, row in enumerate(timeline):
        is_last = i == len(timeline) - 1
        xf_out = row["transition_out"] in OVERLAP and not is_last
        xf_kind, xf_dur = OVERLAP.get(row["transition_out"], ("fade", 0.0))
        length = row["duration"] + (xf_dur if xf_out else 0)
        out = clips_dir / f"{row['id']}.mp4"
        # caché: si el segmento, su duración, su voz y la versión visual no cambiaron, se reutiliza el clip
        voice = project.path("audio", "voice", f"{row['id']}.wav")
        visual_seg = {k: v for k, v in segs[row["id"]].items() if k != "audio"}  # el audio no cambia la imagen
        sig = hashlib.sha1(json.dumps([visual_seg, round(length, 3), VISUAL_VERSION,
                                       voice.stat().st_mtime if voice.exists() else 0],
                                      ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        sig_file = out.with_suffix(".sig")
        cached = out.exists() and sig_file.exists() and sig_file.read_text() == sig
        print(f"  clip {row['id']}: {length:5.2f}s · {segs[row['id']]['visual'].get('type')}"
              f"{' (caché)' if cached else ''}")
        if not cached:
            make_clip(project, segs[row["id"]], length, out, assets)
            sig_file.write_text(sig)
        out = apply_dips(out, length, fade_in=(prev_t == "dip_to_black" or i == 0),
                         fade_out=(row["transition_out"] == "dip_to_black" or is_last))
        clips.append({"path": out, "d": row["duration"], "len": length, "xf_out": xf_out, "xf": (xf_kind, xf_dur)})
        prev_t = row["transition_out"]
    if only_clips:
        return clips_dir

    # 2) tramos unidos por fundido cruzado
    runs, cur = [], []
    for c in clips:
        cur.append(c)
        if not c["xf_out"]:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    parts = []
    for k, r in enumerate(runs):
        if len(r) == 1:
            parts.append(r[0]["path"])
            continue
        inputs, chain, last, offset = [], [], "[0:v]", 0.0
        for j, c in enumerate(r):
            inputs += ["-i", c["path"]]
        for j in range(1, len(r)):
            offset += r[j - 1]["d"]
            tag = f"[x{j}]"
            kind, dur = r[j - 1]["xf"]
            chain.append(f"{last}[{j}:v]xfade=transition={kind}:duration={dur}:offset={offset:.3f}{tag}")
            last = tag
        out = project.path("build", f"run_{k:03d}.mp4")
        run_ffmpeg([*inputs, "-filter_complex", ";".join(chain), "-map", last, "-an", *INTERMEDIATE, out])
        parts.append(out)

    # 3) concatenar sin recodificar
    lst = project.path("build", "concat.txt")
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    video = project.path("build", "video_only.mp4")
    run_ffmpeg(["-f", "concat", "-safe", 0, "-i", lst, "-c", "copy", video])

    # 4) unir con el audio y exportar
    mix = project.path("audio", "mix.wav")
    final = project.path("export", "final.mp4")
    final.parent.mkdir(exist_ok=True)
    args = ["-i", video]
    if mix.exists():
        args += ["-i", mix, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "320k", "-ar", 48000]
    else:
        print("  aviso: no hay audio/mix.wav; se exporta sin audio (ejecuta: python -m studio audio)")
    run_ffmpeg([*args, *FINAL[encoder], "-r", FPS, "-movflags", "+faststart", "-shortest", final])
    expected = sum(r["duration"] for r in timeline)
    real = duration(final)
    print(f"  exportado {final} · {real:.2f}s (esperado {expected:.2f}s)")
    project.log(10, f"Montaje exportado ({encoder}): {real:.1f}s", "done")
    return final


if __name__ == "__main__":
    run(Project(sys.argv[1]), *(sys.argv[2:3] or []))
