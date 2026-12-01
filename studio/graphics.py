"""Gráficos animados generados por código (paleta y tipografía de la marca).

Cada generador es una función frame(t, dur) -> PIL.Image (1920×1080 RGB). render() canaliza los
fotogramas a FFmpeg. También genera los rótulos superpuestos (PNG con transparencia).

Tipos: title_card, data_card, countdown, timeline, map_point, map_route, chart_bar, chart_line.
"""
from __future__ import annotations

import json
import math
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

from .common import FPS, H, LIBRARY, PALETTE, W, font, tool

C = PALETTE


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), C["carbon"])
    return img, ImageDraw.Draw(img)


def fade_color(col, a: float, bg=C["carbon"]):
    return tuple(int(bg[i] + (col[i] - bg[i]) * a) for i in range(3))


def text_center(d, xy, text, fnt, fill):
    d.text(xy, text, font=fnt, fill=fill, anchor="mm")


def wrap(text: str, fnt, max_w: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if fnt.getlength(trial) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])


def source_note(d, text: str | None, a: float = 1.0):
    if text:
        d.text((W - 60, H - 40), f"Fuente: {text}", font=font("mono", 26), fill=fade_color(C["muted"], a),
               anchor="rs")


# ── Generadores ────────────────────────────────────────────────────────────────

def g_title_card(p: dict):
    def frame(t, dur):
        img, d = canvas()
        a = ease(t / 0.8) * (1 - ease((t - dur + 0.6) / 0.6))
        y = H / 2 - 30 + 20 * (1 - ease(t / 0.8))
        lines = wrap(p.get("text", "").upper(), font("display_bold", 110), W - 300)
        for i, line in enumerate(lines):
            text_center(d, (W / 2, y + (i - (len(lines) - 1) / 2) * 120), line, font("display_bold", 110),
                        fade_color(C["paper"], a))
        bar = int(240 * ease((t - 0.3) / 0.8))
        d.rectangle([W / 2 - bar / 2, y + 60 * len(lines) + 20, W / 2 + bar / 2, y + 60 * len(lines) + 28],
                    fill=fade_color(C["amber"], a))
        if p.get("sub"):
            text_center(d, (W / 2, y + 60 * len(lines) + 90), p["sub"], font("mono", 40), fade_color(C["muted"], a))
        return img
    return frame


def g_data_card(p: dict):
    raw = str(p.get("value", ""))
    num = None
    try:
        num = float(raw.replace(".", "").replace(",", "."))
    except ValueError:
        pass

    def frame(t, dur):
        img, d = canvas()
        a = ease(t / 0.6)
        if num is not None and num.is_integer():
            shown = f"{int(num * ease(t / 1.6)):,}".replace(",", ".")
        else:
            shown = raw
        text_center(d, (W / 2, H / 2 - 60), p.get("prefix", "") + shown + p.get("suffix", ""),
                    font("display_bold", 220), fade_color(C["amber"], a))
        for i, line in enumerate(wrap(p.get("context", ""), font("display", 54), 1400)):
            text_center(d, (W / 2, H / 2 + 110 + i * 66), line, font("display", 54), fade_color(C["paper"], a))
        source_note(d, p.get("source"), a)
        return img
    return frame


def _parse_t(s: str) -> int:
    sign = -1 if s.strip().upper().startswith("T-") else 1
    mm, ss = s.strip().upper().lstrip("T").lstrip("-+").split(":")
    return sign * (int(mm) * 60 + int(ss))


def g_countdown(p: dict):
    start, end = _parse_t(p.get("start", "T-01:00")), _parse_t(p.get("end", "T-00:00"))

    def frame(t, dur):
        img, d = canvas()
        v = start + (end - start) * min(1.0, t / max(0.1, dur - 0.5))
        v = round(v)
        sign = "−" if v < 0 else "+"
        mm, ss = divmod(abs(v), 60)
        col = C["red"] if abs(v) <= 10 and end == 0 else C["amber"]
        text_center(d, (W / 2, H / 2 - 20), f"T{sign}{mm:02d}:{ss:02d}", font("mono_bold", 240), col)
        if p.get("label"):
            text_center(d, (W / 2, H / 2 + 170), p["label"].upper(), font("display", 56), C["paper"])
        return img
    return frame


def g_timeline(p: dict):
    events = p.get("events", [])
    hi = p.get("highlight")
    n = max(1, len(events))
    x0, x1, y = 160, W - 160, H / 2 + 40

    def frame(t, dur):
        img, d = canvas()
        prog = ease(t / max(0.5, dur * 0.7))
        d.line([x0, y, x0 + (x1 - x0) * prog, y], fill=C["muted"], width=6)
        for i, ev in enumerate(events):
            x = x0 + (x1 - x0) * (i / (n - 1) if n > 1 else 0.5)
            appear = ease((prog * (n - 1 if n > 1 else 1) - i + 0.5) * 2) if n > 1 else prog
            if appear <= 0:
                continue
            col = C["amber"] if i == hi else C["paper"]
            r = 18 if i == hi else 12
            d.ellipse([x - r, y - r, x + r, y + r], fill=fade_color(col, appear))
            up = i % 2 == 0
            x = min(max(x, 200), W - 200)  # que las etiquetas no se salgan por los bordes
            d.text((x, y - 50 if up else y + 50), str(ev.get("date", "")), font=font("mono_bold", 40),
                   fill=fade_color(col, appear), anchor="ms" if up else "mt")
            lab_lines = wrap(str(ev.get("label", "")), font("display", 38), 330)
            for j, line in enumerate(lab_lines):
                yy = y - 110 - (len(lab_lines) - 1 - j) * 44 if up else y + 110 + j * 44
                d.text((x, yy), line, font=font("display", 38), fill=fade_color(C["paper"], appear * 0.9),
                       anchor="ms" if up else "mt")
        return img
    return frame


@lru_cache(maxsize=1)
def _countries():
    data = json.loads((LIBRARY / "maps" / "ne_50m_admin_0_countries.geojson").read_text(encoding="utf-8"))
    polys = []
    for f in data["features"]:
        geom = f["geometry"]
        rings = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for poly in rings:
            polys.append(poly[0])  # anillo exterior
    return polys


def _projector(points: list[tuple[float, float]], pad_deg: float):
    lats = [p[0] for p in points]
    lons = [p[1] for p in points]
    lat_c = (min(lats) + max(lats)) / 2
    k = math.cos(math.radians(lat_c))
    span_lon = max((max(lons) - min(lons)) + 2 * pad_deg, 0.2)
    span_lat = max((max(lats) - min(lats)) + 2 * pad_deg, 0.2)
    scale = min((W - 200) / (span_lon * k), (H - 200) / span_lat)
    lon_c = (min(lons) + max(lons)) / 2

    def proj(lat, lon):
        return W / 2 + (lon - lon_c) * k * scale, H / 2 - (lat - lat_c) * scale
    return proj, scale


@lru_cache(maxsize=4)
def _lines(name: str):
    """Polilíneas (lon, lat) de un GeoJSON de líneas de Natural Earth (estados, ríos), si está descargado."""
    path = LIBRARY / "maps" / name
    if not path.exists():
        return []
    out = []
    for f in json.loads(path.read_text(encoding="utf-8"))["features"]:
        g = f.get("geometry") or {}
        parts = [g["coordinates"]] if g.get("type") == "LineString" else g.get("coordinates", [])
        out.extend(parts)
    return out


def _visible(pts):
    xs = [x for x, _ in pts]
    ys = [y for _, y in pts]
    return not (max(xs) < -50 or min(xs) > W + 50 or max(ys) < -50 or min(ys) > H + 50)


def _basemap(proj) -> Image.Image:
    img, d = canvas()
    for ring in _countries():
        pts = [proj(lat, lon) for lon, lat in ring]
        if _visible(pts):
            d.polygon(pts, fill=(34, 39, 47), outline=(70, 78, 92))
    for line in _lines("ne_10m_rivers_lake_centerlines.geojson"):
        pts = [proj(lat, lon) for lon, lat in line]
        if len(pts) > 1 and _visible(pts):
            d.line(pts, fill=(40, 74, 108), width=3)
    for line in _lines("ne_50m_admin_1_states_provinces_lines.geojson"):
        pts = [proj(lat, lon) for lon, lat in line]
        if len(pts) > 1 and _visible(pts):
            d.line(pts, fill=(88, 96, 110), width=2)
    return img


def _places(d, proj, places, a=1.0):
    """places: [{"at": [lat, lon], "label": "...", "region": false}] — ciudades (punto) o regiones (texto grande)."""
    for pl in places or []:
        x, y = proj(*pl["at"])
        if pl.get("region"):
            d.text((x, y), pl["label"].upper(), font=font("display", 64), fill=fade_color(C["muted"], a, (34, 39, 47)),
                   anchor="mm")
        else:
            d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=fade_color(C["paper"], a, (34, 39, 47)))
            d.text((x + 16, y + 4), pl["label"], font=font("display", 38), fill=fade_color(C["paper"], a, (34, 39, 47)),
                   anchor="lm")


def g_map_point(p: dict):
    lat, lon = p["at"]
    radius_km = p.get("radius_km")
    pad = max(1.5, (radius_km or 0) / 111 * 2.5) if p.get("zoom") is None else float(p["zoom"])
    proj, scale = _projector([(lat, lon)], pad)
    base = _basemap(proj)
    x, y = proj(lat, lon)

    def frame(t, dur):
        img = base.copy()
        d = ImageDraw.Draw(img)
        a = ease(t / 0.6)
        if radius_km:
            r = radius_km / 111 * scale * ease((t - 0.4) / 1.2)
            d.ellipse([x - r, y - r, x + r, y + r], outline=fade_color(C["amber"], a, (34, 39, 47)), width=4)
        _places(d, proj, p.get("places"), ease(t / 0.8))
        pulse = 14 + 6 * math.sin(t * 4)
        d.ellipse([x - pulse, y - pulse, x + pulse, y + pulse], fill=fade_color(C["red"], a, (34, 39, 47)))
        if p.get("label"):
            d.text((x + 34, y - 10), p["label"].upper(), font=font("display_bold", 58),
                   fill=fade_color(C["paper"], a, (34, 39, 47)), anchor="ls")
        source_note(d, "Natural Earth", 1.0)
        return img
    return frame


def g_map_route(p: dict):
    (la1, lo1), (la2, lo2) = p["from"], p["to"]
    dist = math.dist((la1, lo1), (la2, lo2))
    proj, _ = _projector([(la1, lo1), (la2, lo2)], float(p.get("zoom") or max(0.3, dist * 0.6)))
    base = _basemap(proj)
    a_xy, b_xy = proj(la1, lo1), proj(la2, lo2)
    labels = p.get("labels", ["", ""])

    def frame(t, dur):
        img = base.copy()
        d = ImageDraw.Draw(img)
        _places(d, proj, p.get("places"), ease(t / 0.8))
        prog = ease((t - 0.4) / max(0.6, dur * 0.55))
        ex = a_xy[0] + (b_xy[0] - a_xy[0]) * prog
        ey = a_xy[1] + (b_xy[1] - a_xy[1]) * prog
        d.line([a_xy, (ex, ey)], fill=C["amber"], width=7)
        for (x, y), lab, show in ((a_xy, labels[0], 1.0), (b_xy, labels[1], ease((prog - 0.9) * 10))):
            if show <= 0:
                continue
            d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=fade_color(C["paper"], show, (34, 39, 47)))
            if lab:
                d.text((x, y - 34), lab.upper(), font=font("display_bold", 50),
                       fill=fade_color(C["paper"], show, (34, 39, 47)), anchor="ms")
        if p.get("distance_label") and prog > 0.95:
            mx, my = (a_xy[0] + b_xy[0]) / 2, (a_xy[1] + b_xy[1]) / 2
            d.text((mx, my + 50), p["distance_label"], font=font("mono_bold", 48), fill=C["amber"], anchor="mt")
        source_note(d, "Natural Earth", 1.0)
        return img
    return frame


def _chart_frame(p: dict, kind: str):
    series = p.get("series", [])
    xs = p.get("x", [])
    vals = [v for s in series for v in s["values"]]
    vmax = max(vals) if vals else 1
    left, right, top, bottom = 220, W - 140, 200, H - 200

    def frame(t, dur):
        img, d = canvas()
        prog = ease(t / max(0.6, dur * 0.6))
        if p.get("title"):
            d.text((left, 110), p["title"], font=font("display_bold", 64), fill=C["paper"], anchor="ls")
        d.line([left, bottom, right, bottom], fill=C["muted"], width=3)
        n = max(1, len(xs))
        for si, s in enumerate(series):
            col = C["amber"] if si == 0 else C["blueprint"]
            pts = []
            for i, v in enumerate(s["values"]):
                x = left + (right - left) * ((i + 0.5) / n)
                h = (bottom - top) * (v / vmax)
                if kind == "bar":
                    bw = (right - left) / n * 0.6 / max(1, len(series))
                    bx = x - (right - left) / n * 0.3 + si * bw
                    hh = h * ease(prog * 1.3 - i * 0.3 / n)
                    hl = p.get("highlight") == i
                    d.rectangle([bx, bottom - hh, bx + bw - 6, bottom], fill=C["red"] if hl else col)
                    if hh > 0.95 * h:
                        d.text((bx + bw / 2, bottom - hh - 14), f"{v:g}{p.get('unit', '')}",
                               font=font("mono", 34), fill=C["paper"], anchor="ms")
                else:
                    pts.append((x, bottom - h))
            if kind == "line" and pts:
                k = max(2, int(len(pts) * prog) + 1)
                d.line(pts[:k], fill=col, width=7)
        for i, lab in enumerate(xs):
            d.text((left + (right - left) * ((i + 0.5) / n), bottom + 24), str(lab), font=font("mono", 32),
                   fill=C["muted"], anchor="mt")
        source_note(d, p.get("source"))
        return img
    return frame


def g_dam_section(p: dict):
    """Corte esquemático de una presa de materiales sueltos con zanja de llave, revelado por capas.

    params: show = capas ya visibles; new = capas que aparecen en este segmento (animadas);
            water = nivel del embalse 0–1 (o [desde, hasta] para animar); labels = True/False.
    Capas: rock, joints, dam, core, trench, curtain, water, seepage, nofilter, piping, breach.
    """
    import random
    show = set(p.get("show", [])) | set(p.get("new", []))
    new = set(p.get("new", []))
    rng = random.Random(7)
    ground, crest_y = 640, 250
    base_l, base_r, top_l, top_r = 300, 1620, 900, 1020
    core = [(820, ground), (1100, ground), (1000, crest_y + 10), (920, crest_y + 10)]
    trench = [(830, ground), (1090, ground), (1020, ground + 190), (900, ground + 190)]
    joints = []
    for _ in range(46):
        x, y = rng.uniform(40, W - 40), rng.uniform(ground + 20, H - 30)
        a, ln = rng.uniform(-0.9, 0.9) + (math.pi / 2 if rng.random() < 0.5 else 0), rng.uniform(40, 110)
        joints.append(((x, y), (x + ln * math.cos(a), y + ln * math.sin(a))))
    seep = [(250, ground + 110), (520, ground + 120), (760, ground + 230), (940, ground + 250),
            (1080, ground + 215), (1110, ground + 120), (1100, ground + 20)]
    pipe = [(1100, ground + 10), (1070, ground - 40), (1040, ground - 70), (1010, ground - 80)]
    lab_font = font("display", 40)

    def appear(layer, t, delay=0.0, dur=1.2):
        if layer not in show:
            return 0.0
        return ease((t - delay) / dur) if layer in new else 1.0

    def poly_lerp(pts, a):
        k = max(1, int(round((len(pts) - 1) * a)))
        return pts[:k + 1]

    def label(d, xy, text, a, anchor="ls", col=C["paper"]):
        if a > 0 and p.get("labels", True):
            x0, y0, x1, y1 = d.textbbox(xy, text, font=lab_font, anchor=anchor)
            d.rectangle([x0 - 10, y0 - 6, x1 + 10, y1 + 8], fill=fade_color((14, 16, 20), a * 0.85))
            d.text(xy, text, font=lab_font, fill=fade_color(col, a), anchor=anchor)

    def frame(t, dur):
        img, d = canvas()
        # roca de cimentación
        a = appear("rock", t, 0)
        if a:
            d.rectangle([0, ground, W, H], fill=fade_color((52, 46, 44), a))
            label(d, (60, H - 50), "ROCA VOLCÁNICA (RIOLITA)", a, col=C["muted"])
        a = appear("joints", t, 0.2, 1.6)
        for i, (p1, p2) in enumerate(joints):
            ai = max(0.0, min(1.0, a * len(joints) / 12 - i / 12)) if "joints" in new else a
            if ai > 0:
                d.line([p1, p2], fill=fade_color((120, 110, 100), ai, (52, 46, 44)), width=3)
        if appear("joints", t, 0.2, 1.6) > 0.9:
            label(d, (60, ground + 60), "Llena de grietas (diaclasas)", appear("joints", t, 1.2, 0.6), col=C["paper"])
        # embalse
        lvl = p.get("water", 0.85)
        lvl = (lvl[0] + (lvl[1] - lvl[0]) * ease(t / max(1, dur * 0.8))) if isinstance(lvl, list) else lvl
        a = appear("water", t, 0)
        if a:
            wy = ground - (ground - crest_y) * lvl
            frac = (ground - wy) / (ground - crest_y)
            face_x = base_l + (top_l - base_l) * frac
            d.polygon([(0, wy), (face_x, wy), (base_l, ground), (0, ground)], fill=fade_color((28, 64, 98), a))
            label(d, (60, wy - 18), "EMBALSE", a)
        # terraplén y núcleo
        a = appear("dam", t, 0)
        if a:
            d.polygon([(base_l, ground), (top_l, crest_y), (top_r, crest_y), (base_r, ground)],
                      fill=fade_color((150, 132, 98), a))
            if "piping" not in show:
                label(d, (1330, 470), "Terraplén", a)
        a = appear("core", t, 0.1)
        if a:
            d.polygon(core, fill=fade_color((196, 176, 128), a, (150, 132, 98)))
            if "breach" not in show:
                label(d, (960, crest_y - 24), "Núcleo de limo (loess)", a, anchor="ms")
        # zanja de llave
        a = appear("trench", t, 0.1)
        if a:
            d.polygon(trench, fill=fade_color((196, 176, 128), a, (52, 46, 44)), outline=fade_color(C["amber"], a))
            if "nofilter" not in show:
                label(d, (1135, ground + 175), "Zanja de llave: 21 m en la roca,", a)
                label(d, (1135, ground + 220), "rellena del mismo limo", a)
        # pantalla de inyecciones (una sola fila)
        a = appear("curtain", t, 0.1)
        if a:
            y = ground + 190
            end = ground + 190 + (H - 60 - ground - 190) * a
            while y < end:
                d.line([(960, y), (960, min(y + 18, end))], fill=C["amber"], width=6)
                y += 30
            label(d, (985, H - 70), "Pantalla de inyecciones: una sola fila", a, col=C["amber"])
        # filtración por las grietas
        a = appear("seepage", t, 0.2, 1.8)
        if a:
            pts = poly_lerp(seep, a)
            d.line(pts, fill=C["amber"], width=7, joint="curve")
            x, y = pts[-1]
            d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=C["amber"])
            label(d, (380, ground + 300), "El agua rodea la pantalla por las grietas", a, col=C["amber"])
        # sin filtro
        a = appear("nofilter", t, 0.2)
        if a:
            x, y = 1100, ground + 30
            d.ellipse([x - 46, y - 46, x + 46, y + 46], outline=fade_color(C["red"], a), width=6)
            label(d, (1160, ground + 95), "Sin filtro aguas abajo", a, col=C["red"])
        # erosión interna (piping)
        a = appear("piping", t, 0.2, 2.2)
        if a:
            pts = poly_lerp(pipe, a)
            d.line(pts, fill=C["red"], width=int(10 + 16 * a), joint="curve")
            label(d, (1130, ground - 150), "Erosión interna: el agua arrastra el limo", a, col=C["red"])
        # brecha
        a = appear("breach", t, 0.0, 2.5)
        if a:
            gap = [(1000 + 40 * (1 - a), crest_y), (1020 + 60 * a, crest_y), (1120, ground), (1060 - 120 * a, ground)]
            d.polygon(gap, fill=C["carbon"])
            label(d, (1060, crest_y - 30), "BRECHA", a, anchor="ms", col=C["red"])
        d.text((W - 60, 60), "Esquema, no a escala", font=font("mono", 28), fill=C["muted"], anchor="rt")
        if p.get("source"):
            source_note(d, p["source"])
        return img
    return frame


GENERATORS = {
    "dam_section": g_dam_section,
    "title_card": g_title_card, "data_card": g_data_card, "countdown": g_countdown, "timeline": g_timeline,
    "map_point": g_map_point, "map_route": g_map_route,
    "chart_bar": lambda p: _chart_frame(p, "bar"), "chart_line": lambda p: _chart_frame(p, "line"),
}

# Modalidad dinámica: escenas de dibujos animados (studio/cartoon.py)
from .cartoon import GENERATORS as _CARTOON  # noqa: E402

GENERATORS.update(_CARTOON)


def render(kind: str, params: dict, dur: float, out: Path, encode: list[str]) -> Path:
    if kind not in GENERATORS:
        raise ValueError(f"Generador desconocido '{kind}'. Disponibles: {sorted(GENERATORS)}")
    frame_fn = GENERATORS[kind](params)
    n = max(1, round(dur * FPS))
    out.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
                             "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *encode, str(out)],
                            stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(n):
            proc.stdin.write(frame_fn(i / FPS, dur).tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    if proc.wait() != 0:
        raise RuntimeError(f"FFmpeg falló renderizando {kind}: {proc.stderr.read().decode(errors='replace')[-800:]}")
    return out


def render_overlay(overlay: dict, out: Path) -> Path:
    """Rótulo superpuesto como PNG transparente 1920×1080 (estilos: timestamp, label, quote, data)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    style, text = overlay.get("style", "label"), overlay.get("text", "")
    box = (*C["carbon"], 215)
    if style == "timestamp":
        f = font("mono_bold", 46)
        x, y = 80, H - 150
        tw = f.getlength(text)
        d.rectangle([x - 22, y - 16, x + tw + 22, y + 66], fill=box)
        d.rectangle([x - 22, y - 16, x - 14, y + 66], fill=(*C["amber"], 255))
        d.text((x, y), text, font=f, fill=(*C["paper"], 255))
    elif style == "quote":
        f = font("display", 54)
        lines = wrap(f"«{text}»", f, 1400)
        y0 = H - 140 - 66 * len(lines)
        d.rectangle([180, y0 - 30, W - 180, H - 90], fill=box)
        for i, line in enumerate(lines):
            d.text((W / 2, y0 + i * 66), line, font=f, fill=(*C["paper"], 255), anchor="mt")
        if overlay.get("source"):
            d.text((W - 220, H - 110), f"— {overlay['source']}", font=font("mono", 30),
                   fill=(*C["muted"], 255), anchor="rs")
    elif style == "data":
        f = font("display_bold", 120)
        d.rectangle([80, 80, 80 + f.getlength(text) + 60, 240], fill=box)
        d.text((110, 100), text, font=f, fill=(*C["amber"], 255))
    else:  # label
        f = font("display_bold", 52)
        tw = f.getlength(text.upper())
        x, y = overlay.get("x", 100), overlay.get("y", 100)
        d.rectangle([x - 18, y - 12, x + tw + 18, y + 70], fill=box)
        d.text((x, y), text.upper(), font=f, fill=(*C["paper"], 255))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out
