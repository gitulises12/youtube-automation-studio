"""Etapa 12: miniaturas con la plantilla de CAUSA RAÍZ.

Lee export/thumbnail_spec.json:
{"variants": [{"name": "a", "asset_id": "A001", "text": "NO FUE EL VIENTO",
               "focus": [0.55, 0.45, 0.12], "stamp": "CASO 01", "crop_x": 0.5}]}
focus = [x, y, radio] relativos (0–1) para el círculo ámbar sobre el punto del fallo.
Genera export/thumbnail[_b].png (1280×720, <2 MB) y una vista previa a 168×94 para comprobar legibilidad.
"""
from __future__ import annotations

import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .common import PALETTE, Project, font

TW, TH = 1280, 720
C = PALETTE


def cover(img: Image.Image, crop_x: float = 0.5, crop_y: float = 0.5) -> Image.Image:
    s = max(TW / img.width, TH / img.height)
    im = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    left = int((im.width - TW) * crop_x)
    top = int((im.height - TH) * crop_y)
    return im.crop((left, top, left + TW, top + TH))


def make_cartoon(project: Project, v: dict, out_name: str) -> dict:
    """Miniatura de la modalidad dinámica: fotograma de dibujos animados + texto grueso con contorno.
    v = {"scene": {params de cartoon_scene}, "t": segundo del fotograma, "text": "…", "emph": "palabra"}."""
    from .graphics import GENERATORS
    frame = GENERATORS["cartoon_scene"]({**v["scene"], "camera": v.get("camera", False)})(v.get("t", 2.0), 4.0)
    img = frame.resize((TW, TH), Image.LANCZOS)
    img = ImageEnhance.Color(img).enhance(1.15)
    d = ImageDraw.Draw(img)
    text = v.get("text", "").upper()
    if len(text.split()) > 4:
        print(f"  aviso: '{text}' tiene más de 4 palabras")
    f = font("display_bold", v.get("size", 120))
    lines = [text] if f.getlength(text) < TW * 0.9 else _two_lines(text, f)
    pos = v.get("text_pos", "top")
    y0 = 40 if pos == "top" else TH - 60 - 124 * len(lines)
    emph = (v.get("emph") or "").upper()
    for i, line in enumerate(lines):
        x = (TW - f.getlength(line)) / 2
        y = y0 + i * 124
        d.text((x + 8, y + 8), line, font=f, fill=(0, 0, 0))  # sombra
        cx = x
        for word in line.split(" "):
            col = C["amber"] if emph and word.strip("¿?¡!.,") == emph else (255, 255, 255)
            d.text((cx, y), word, font=f, fill=col, stroke_width=8, stroke_fill=(27, 31, 38))
            cx += f.getlength(word + " ")
    return _save(project, img, out_name)


def make(project: Project, v: dict, out_name: str) -> dict:
    if v.get("scene"):
        return make_cartoon(project, v, out_name)
    asset = project.assets[v["asset_id"]]
    src = Image.open(project.path(asset["path"])).convert("RGB")
    if v.get("crop"):  # [izq, arriba, der, abajo] relativos: quita bordes de escaneo
        l, t, r, b = v["crop"]
        src = src.crop((int(l * src.width), int(t * src.height), int(r * src.width), int(b * src.height)))
    img = cover(src, v.get("crop_x", 0.5), v.get("crop_y", 0.5))
    img = ImageEnhance.Color(img).enhance(v.get("saturation", 0.6))
    img = ImageEnhance.Contrast(img).enhance(1.25)
    # viñeta
    mask = Image.new("L", (TW, TH), 0)
    ImageDraw.Draw(mask).ellipse([-TW * 0.25, -TH * 0.35, TW * 1.25, TH * 1.35], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(120))
    img = Image.composite(img, Image.new("RGB", (TW, TH), C["carbon"]), mask)
    # degradado oscuro bajo el texto: garantiza contraste sobre fotos claras
    grad = Image.linear_gradient("L").resize((TW, TH))
    grad = grad.point(lambda v: max(0, int((v - 255 * 0.38) / (255 * 0.62) * 235)))
    img = Image.composite(Image.new("RGB", (TW, TH), C["carbon"]), img, grad)
    d = ImageDraw.Draw(img)
    if v.get("focus"):
        fx, fy, fr = v["focus"]
        x, y, r = fx * TW, fy * TH, fr * TH
        for w, col in ((16, (0, 0, 0)), (9, C["amber"])):
            d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=w)
    text = v.get("text", "").upper()
    if len(text.split()) > 3:
        print(f"  aviso: '{text}' tiene más de 3 palabras")
    f = font("display_bold", 132)
    lines = [text] if f.getlength(text) < TW * 0.62 else _two_lines(text, f)
    y0 = TH - 70 - 128 * len(lines)
    for i, line in enumerate(lines):
        for dx, dy in ((5, 5), (3, 3)):
            d.text((64 + dx, y0 + i * 128 + dy), line, font=f, fill=C["carbon"])
        d.text((64, y0 + i * 128), line, font=f, fill=C["paper"])
    if v.get("stamp"):
        fs = font("mono_bold", 38)
        tw = fs.getlength(v["stamp"])
        d.rectangle([48, 44, 48 + tw + 36, 104], fill=C["carbon"])
        d.rectangle([48, 44, 56, 104], fill=C["amber"])
        d.text((72, 52), v["stamp"], font=fs, fill=C["paper"])
    return _save(project, img, out_name)


def _save(project: Project, img, out_name: str) -> dict:
    out = project.path("export", out_name)
    img.save(out, optimize=True)
    if out.stat().st_size > 2 * 1024 * 1024:
        out = out.with_suffix(".jpg")
        img.save(out, quality=90)
    preview = project.path("build", f"preview_{out.stem}_168x94.png")
    preview.parent.mkdir(exist_ok=True)
    img.resize((168, 94), Image.LANCZOS).save(preview)
    kb = out.stat().st_size // 1024
    print(f"  {out.name}: {TW}x{TH}, {kb} KB · vista previa {preview.name}")
    return {"file": str(out), "kb": kb, "preview": str(preview)}


def _two_lines(text, f):
    words = text.split()
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        score = max(f.getlength(a), f.getlength(b))
        if best is None or score < best[0]:
            best = (score, [a, b])
    return best[1] if best else [text]


def run(project: Project) -> list[dict]:
    spec = project.read("export/thumbnail_spec.json")
    results = []
    for i, v in enumerate(spec["variants"]):
        name = "thumbnail.png" if i == 0 else f"thumbnail_{v.get('name', chr(97 + i))}.png"
        results.append(make(project, v, name))
    project.log(12, f"{len(results)} miniaturas generadas", "done")
    return results


if __name__ == "__main__":
    run(Project(sys.argv[1]))
