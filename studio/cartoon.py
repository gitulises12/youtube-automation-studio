"""Modalidad DINÁMICA: escenas de dibujos animados generadas por código (estilo plano con contorno).

Todo es original del canal (personaje «Raíz», el inspector con casco) y no depende de IA ni de GPU.
Se dibuja a resolución doble y se reduce (antialias). Generadores:
  cartoon_scene  {bg, character, props, caption, bubble}
  kinetic_text   {lines: ["texto", "*énfasis*"], bg}
  question_card  {question, sub}

Personaje: {"pose": idle|point|shrug|think|shock, "expr": neutral|happy|worried|shock|smug,
            "x": 0–1, "y": 0–1, "scale": 1, "enter": true, "face": 1|-1}
Props: {"kind": dam|water|bulldozer|clock|doc|money|house|sign|arrow|check|cross|crack|magnifier,
        "x": 0–1, "y": 0–1, "scale": 1, "anim": pop|bob|shake|drive|sink|rise|none, "delay": s, ...params}
"""
from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageDraw

from .common import FPS, H, W, font

SS = 2  # supersampling
SW, SH = W * SS, H * SS
K = {
    "ink": (27, 31, 38), "sky": (143, 211, 244), "sky2": (205, 236, 250), "grass": (123, 198, 126),
    "ground": (196, 160, 110), "dam": (217, 178, 111), "dam2": (190, 150, 88), "water": (63, 167, 214),
    "water2": (40, 130, 180), "amber": (242, 169, 0), "red": (232, 72, 85), "white": (250, 248, 242),
    "paper": (245, 240, 225), "skin": (246, 200, 160), "blue": (52, 101, 164), "green": (76, 175, 80),
    "grey": (150, 156, 168), "night": (36, 42, 64), "lab": (232, 228, 218),
}
OUT = 7 * SS  # grosor del contorno


def ease_back(x: float) -> float:
    """Entrada con rebote (overshoot)."""
    x = max(0.0, min(1.0, x))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def anim_offset(anim: str, t: float, delay: float = 0.0):
    """Devuelve (dx, dy, escala, rotación) en píxeles de pantalla para una animación sencilla."""
    lt = t - delay
    if lt < 0 and anim == "pop":
        return 0, 0, 0.0, 0
    if anim == "pop":
        return 0, 0, ease_back(lt / 0.45), 0
    if anim == "bob":
        return 0, 10 * math.sin(lt * 3.2), 1.0, 0
    if anim == "shake":
        return 9 * math.sin(lt * 45) * max(0.0, 1 - lt / 1.5), 0, 1.0, 0
    if anim == "drive":
        return -420 * (1 - ease(lt / 1.6)), 4 * math.sin(lt * 20), 1.0, 0
    if anim == "sink":
        return 0, 260 * ease(max(0.0, lt - 0.6) / 1.6), 1.0, -10 * ease(max(0.0, lt - 0.6) / 1.6)
    if anim == "rise":
        return 0, 300 * (1 - ease(lt / 0.8)), 1.0, 0
    return 0, 0, 1.0, 0


class Pen:
    """Dibujo en coordenadas de pantalla (1920×1080) sobre lienzo supersampleado, con contorno."""

    def __init__(self, img: Image.Image):
        self.d = ImageDraw.Draw(img)

    def _p(self, pts):
        return [(x * SS, y * SS) for x, y in pts]

    def poly(self, pts, fill, outline=True):
        self.d.polygon(self._p(pts), fill=fill, outline=K["ink"] if outline else None, width=OUT if outline else 0)

    def rect(self, x0, y0, x1, y1, fill, r=0, outline=True):
        self.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], radius=r * SS, fill=fill,
                                 outline=K["ink"] if outline else None, width=OUT if outline else 0)

    def ellipse(self, cx, cy, rx, ry, fill, outline=True):
        self.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=fill,
                       outline=K["ink"] if outline else None, width=OUT if outline else 0)

    def line(self, pts, fill=None, width=6):
        self.d.line(self._p(pts), fill=fill or K["ink"], width=int(width * SS), joint="curve")

    def text(self, xy, txt, size, fill=None, anchor="mm", kind="display_bold", stroke=0):
        if size < 2:  # al inicio de una animación de rebote el tamaño pasa por 0
            return
        self.d.text((xy[0] * SS, xy[1] * SS), txt, font=font(kind, size * SS), fill=fill or K["ink"], anchor=anchor,
                    stroke_width=stroke * SS, stroke_fill=K["ink"])


# ── Fondos ──────────────────────────────────────────────────────────────────────

@lru_cache(maxsize=8)
def background(kind: str) -> Image.Image:
    img = Image.new("RGB", (SW, SH), K["sky"])
    d = ImageDraw.Draw(img)
    if kind in ("sky", "valley", "canyon"):
        for i in range(SH):  # degradado de cielo
            a = i / SH
            d.line([(0, i), (SW, i)], fill=tuple(int(K["sky2"][c] * (1 - a) + K["sky"][c] * a) for c in range(3)))
        pen = Pen(img)
        if kind == "canyon":
            pen.poly([(0, 520), (420, 470), (700, 600), (0, 760)], (176, 132, 96))
            pen.poly([(1920, 500), (1480, 460), (1200, 600), (1920, 760)], (176, 132, 96))
        pen.poly([(0, 760), (1920, 760), (1920, 1080), (0, 1080)], K["grass"])
    elif kind == "night":
        d.rectangle([0, 0, SW, SH], fill=K["night"])
        pen = Pen(img)
        for i in range(40):
            x, y = (i * 397) % 1920, (i * 211) % 600
            pen.ellipse(x, y, 3, 3, K["white"], outline=False)
        pen.poly([(0, 800), (1920, 800), (1920, 1080), (0, 1080)], (44, 70, 60))
    elif kind == "lab":
        d.rectangle([0, 0, SW, SH], fill=K["lab"])
        pen = Pen(img)
        for x in range(0, 1920, 120):  # cuadrícula de pizarra
            pen.line([(x, 0), (x, 1080)], fill=(220, 214, 200), width=2)
        for y in range(0, 1080, 120):
            pen.line([(0, y), (1920, y)], fill=(220, 214, 200), width=2)
    elif kind == "home":
        d.rectangle([0, 0, SW, SH], fill=(244, 226, 198))
        pen = Pen(img)
        pen.poly([(0, 800), (1920, 800), (1920, 1080), (0, 1080)], (190, 140, 100))
        for k in range(0, 1920, 160):
            pen.line([(k, 800), (k, 1080)], fill=(170, 120, 85), width=3)
        pen.rect(1350, 180, 1700, 500, K["sky2"], r=10)
        pen.line([(1525, 180), (1525, 500)], width=8)
        pen.line([(1350, 340), (1700, 340)], width=8)
        pen.rect(160, 230, 420, 420, (205, 160, 100), r=6)
        pen.rect(180, 250, 400, 400, (250, 240, 220), r=4)
    elif kind == "classroom":
        d.rectangle([0, 0, SW, SH], fill=(225, 235, 230))
        pen = Pen(img)
        pen.rect(360, 120, 1560, 560, (46, 80, 66), r=12)
        pen.rect(360, 560, 1560, 590, (170, 120, 80), r=4)
        pen.poly([(0, 860), (1920, 860), (1920, 1080), (0, 1080)], (200, 175, 140))
    else:  # plain
        d.rectangle([0, 0, SW, SH], fill=(255, 214, 102))
    return img


def draw_clouds(pen: "Pen", t: float):
    """Nubes con deriva lenta (cada una a su velocidad: sensación de profundidad)."""
    for cx, cy, s, v in ((300, 180, 1.0, 14), (1500, 140, 0.8, 9), (980, 240, 0.6, 6)):
        x0 = (cx + v * t) % 2300 - 190
        for dx, dy, r in ((0, 0, 60), (55, -20, 50), (110, 0, 55), (55, 15, 55)):
            pen.ellipse(x0 + dx * s, cy + dy * s, r * s, r * s * 0.8, K["white"], outline=False)


# ── Personaje «Raíz» (inspector con casco) ────────────────────────────────────

#: Poses del brazo para face=1: (codo, mano) relativos al hombro, en unidades de escala.
#: tool: herramienta que sostiene la mano (clipboard, finger) o None.
ARM_POSES = {
    "idle":    {"l": ((-25, 65), (-35, 130)), "r": ((25, 65), (45, 115)), "tool_l": None, "tool_r": "clipboard"},
    "point":   {"l": ((-25, 65), (-35, 130)), "r": ((75, -25), (150, -75)), "tool_l": None, "tool_r": "finger"},
    "shrug":   {"l": ((-70, 30), (-110, -45)), "r": ((70, 30), (110, -45)), "tool_l": None, "tool_r": None},
    "think":   {"l": ((-25, 65), (-35, 130)), "r": ((45, 40), (-45, -52)), "tool_l": None, "tool_r": None},
    "shock":   {"l": ((-55, -55), (-95, -150)), "r": ((55, -55), (95, -150)), "tool_l": None, "tool_r": None},
    "explain": {"l": ((-45, 55), (-5, 30)), "r": ((45, 55), (25, 15)), "tool_l": None, "tool_r": None},
    "wave":    {"l": ((-25, 65), (-35, 130)), "r": ((70, -20), (85, -135)), "tool_l": None, "tool_r": None},
}


def rig_arms(pa: str, pb: str, blend: float, face: int, t: float, mouth: float) -> dict:
    """Interpola dos poses (pa→pb) y añade gestos: temblor en 'shock', saludo en 'wave', manos al hablar."""
    A, B = ARM_POSES.get(pa, ARM_POSES["idle"]), ARM_POSES.get(pb, ARM_POSES["idle"])
    b = ease(blend)
    out = {}
    for side in ("l", "r"):
        (e1, h1), (e2, h2) = A[side], B[side]
        e = [e1[0] + (e2[0] - e1[0]) * b, e1[1] + (e2[1] - e1[1]) * b]
        h = [h1[0] + (h2[0] - h1[0]) * b, h1[1] + (h2[1] - h1[1]) * b]
        if pb == "shock":
            h[1] += 8 * math.sin(t * 9 + (0 if side == "l" else 1.7))
        if pb == "wave" and side == "r":
            h[0] += 22 * math.sin(t * 9)
        if mouth > 0.1 and pb in ("explain", "idle", "shrug"):
            h[0] += 7 * mouth * math.sin(t * 7.3 + (0 if side == "l" else 2.1))
            h[1] += 9 * mouth * math.cos(t * 6.1 + (0 if side == "l" else 1.3))
        out[side] = (tuple(e), tuple(h))
        out["tool_" + side] = B["tool_" + side] if b > 0.5 else A["tool_" + side]
    if face < 0:  # espejo: el brazo derecho pasa a ser el izquierdo
        mirror = lambda v: ((-v[0][0], v[0][1]), (-v[1][0], v[1][1]))  # noqa: E731
        out = {"l": mirror(out["r"]), "r": mirror(out["l"]), "tool_l": out["tool_r"], "tool_r": out["tool_l"]}
    return out


def character_state(ch: dict, t: float):
    """Pose/expresión/mirada en el instante t. ch["keys"] = [{"t": 0, "pose": "think", "expr": "worried",
    "look": [1, 0]}, {"t": 2.5, "pose": "point"}]: cada clave transiciona en 0,35 s."""
    keys = ch.get("keys")
    if not keys:
        return ch.get("pose", "idle"), ch.get("expr", "neutral"), ch.get("look")
    keys = sorted(keys, key=lambda k: k.get("t", 0))
    cur, prev = keys[0], keys[0]
    for k in keys:
        if k.get("t", 0) <= t:
            prev, cur = cur, k
    pose_from = prev.get("pose", ch.get("pose", "idle"))
    pose_to = cur.get("pose", pose_from)
    blend = min(1.0, max(0.0, (t - cur.get("t", 0)) / 0.35)) if cur is not keys[0] else 1.0
    expr = cur.get("expr", prev.get("expr", ch.get("expr", "neutral")))
    look = cur.get("look", prev.get("look", ch.get("look")))
    return (pose_from, pose_to, blend), expr, look



PERSON = {  # variantes de personaje (para escenas con varias generaciones)
    "inspector": {"hat": "helmet", "shirt": "blue", "vest": True, "hair": None, "glasses": False},
    "kid": {"hat": None, "shirt": "red", "vest": False, "hair": (92, 60, 40), "glasses": False},
    "adult": {"hat": None, "shirt": "green", "vest": False, "hair": (60, 44, 36), "glasses": False},
    "elder": {"hat": None, "shirt": "grey", "vest": False, "hair": (225, 225, 230), "glasses": True},
}


def draw_character(pen: Pen, x: float, y: float, s: float, pose: str, expr: str, t: float, face: int = 1,
                   mouth: float = 0.0, who: str = "inspector", look=None, walk: float = 0.0):
    """Personaje original del canal. (x, y) = pies. s = escala (1 ≈ 360 px de alto).
    mouth = apertura de la boca 0–1 (sincronizada con la voz); who = inspector | kid | adult | elder."""
    st = PERSON.get(who, PERSON["inspector"])
    shirt = K[st["shirt"]]
    breathe = 4 * math.sin(t * 2.4)
    by = y - 150 * s + breathe * s
    # cuerpo
    pen.ellipse(x, by, 95 * s, 120 * s, shirt)
    if st["vest"]:
        pen.poly([(x - 60 * s, by - 70 * s), (x + 60 * s, by - 70 * s), (x + 50 * s, by + 60 * s),
                  (x - 50 * s, by + 60 * s)], K["amber"])
        pen.line([(x - 55 * s, by - 10 * s), (x + 55 * s, by - 10 * s)], fill=K["white"], width=8 * s)
    # piernas
    for i, dx in enumerate((-40, 40)):
        lift = walk * 22 * max(0.0, math.sin(t * 14 + i * math.pi))  # paso: cada pie se levanta por turnos
        stride = walk * 14 * math.sin(t * 14 + i * math.pi)
        pen.rect(x + (dx - 18 + stride) * s, by + 95 * s, x + (dx + 18 + stride) * s, y - lift * s, K["ink"], r=8 * s,
                 outline=False)
        pen.ellipse(x + (dx + 10 * face + stride) * s, y - lift * s, 32 * s, 14 * s, K["ink"], outline=False)
    # brazos: esqueleto (hombro → codo → mano) con poses interpolables y gestos al hablar
    sh_l, sh_r = (x - 85 * s, by - 40 * s), (x + 85 * s, by - 40 * s)
    pa, pb, blend = pose if isinstance(pose, tuple) else (pose, pose, 1.0)
    arms = rig_arms(pa, pb, blend, face, t, mouth)
    for side, sh in (("l", sh_l), ("r", sh_r)):
        (ex, ey), (hx_, hy_) = arms[side]
        elbow = (sh[0] + ex * s, sh[1] + ey * s)
        hand = (sh[0] + hx_ * s, sh[1] + hy_ * s)
        pen.line([sh, elbow, hand], fill=shirt, width=34 * s)
        tool = arms["tool_" + side]
        if tool == "finger":
            d = 1 if hx_ > ex else -1
            pen.line([hand, (hand[0] + d * 42 * s, hand[1] - 8 * s)], fill=K["ink"], width=20 * s)
            pen.line([hand, (hand[0] + d * 40 * s, hand[1] - 8 * s)], fill=K["skin"], width=12 * s)
        pen.ellipse(*hand, 24 * s, 24 * s, K["skin"])
        if tool == "clipboard" and st["vest"]:
            pen.rect(hand[0] - 20 * s, hand[1] - 50 * s, hand[0] + 60 * s, hand[1] + 50 * s, K["paper"], r=6 * s)
            for k in range(3):
                pen.line([(hand[0] - 5 * s, hand[1] - 25 * s + 22 * k * s), (hand[0] + 45 * s, hand[1] - 25 * s + 22 * k * s)],
                         width=4 * s)
            pen.ellipse(*hand, 24 * s, 24 * s, K["skin"])
    # cabeza (leve balanceo y asentimiento al hablar)
    x_body = x
    x = x + 3 * s * math.sin(t * 1.3)
    hy = by - 185 * s + 5 * mouth * s
    pen.ellipse(x, hy, 88 * s, 82 * s, K["skin"])
    # ojos (parpadeo cada ~3 s)
    blink = ((t + 1.4) % 3.1) < 0.12  # desfasado: nunca con los ojos cerrados en el primer fotograma
    for ex in (-30, 30):
        cx = x + ex * s + face * 6 * s
        if blink:
            pen.line([(cx - 16 * s, hy), (cx + 16 * s, hy)], width=6 * s)
        else:
            r = 22 if expr == "shock" else 18
            pen.ellipse(cx, hy - 2 * s, r * s, (r + 4) * s, K["white"])
            lx, ly = look if look else (face * 0.6, 0.0)
            pen.ellipse(cx + lx * 8 * s, hy + ly * 8 * s, 8 * s, 9 * s, K["ink"], outline=False)
    # cejas
    for ex, sgn in ((-30, -1), (30, 1)):
        cx = x + ex * s + face * 6 * s
        if expr == "worried":
            pen.line([(cx - 18 * s, hy - (32 + 8 * sgn) * s), (cx + 18 * s, hy - (32 - 8 * sgn) * s)], width=6 * s)
        elif expr == "smug":
            pen.line([(cx - 18 * s, hy - 34 * s), (cx + 18 * s, hy - (30 + 6 * sgn) * s)], width=6 * s)
        elif expr == "shock":
            pen.line([(cx - 18 * s, hy - 46 * s), (cx + 18 * s, hy - 46 * s)], width=6 * s)
        else:
            pen.line([(cx - 16 * s, hy - 34 * s), (cx + 16 * s, hy - 36 * s)], width=6 * s)
    # boca
    mx, my = x + face * 6 * s, hy + 40 * s
    if mouth > 0.08:  # hablando: apertura proporcional al volumen de la voz en este fotograma
        o = min(1.0, mouth)
        pen.ellipse(mx, my + 4 * s, (14 + 8 * o) * s, (5 + 17 * o) * s, (120, 40, 50))
    elif expr == "happy":
        pen.d.arc([(mx - 30 * s) * SS, (my - 25 * s) * SS, (mx + 30 * s) * SS, (my + 15 * s) * SS], 15, 165,
                  fill=K["ink"], width=int(7 * s * SS))
    elif expr == "shock":
        pen.ellipse(mx, my, 16 * s, 20 * s, K["ink"])
    elif expr == "worried":
        pen.d.arc([(mx - 26 * s) * SS, (my - 4 * s) * SS, (mx + 26 * s) * SS, (my + 30 * s) * SS], 200, 340,
                  fill=K["ink"], width=int(7 * s * SS))
    elif expr == "smug":
        pen.line([(mx - 24 * s, my + 4 * s), (mx + 22 * s, my - 8 * s)], width=7 * s)
    else:
        pen.line([(mx - 18 * s, my), (mx + 18 * s, my)], width=7 * s)
    if st["glasses"]:
        for ex in (-30, 30):
            cx = x + ex * s + face * 6 * s
            pen.d.ellipse([(cx - 24 * s) * SS, (hy - 26 * s) * SS, (cx + 24 * s) * SS, (hy + 22 * s) * SS],
                          outline=K["ink"], width=int(5 * s * SS))
        pen.line([(x - 6 * s + face * 6 * s, hy - 4 * s), (x + 6 * s + face * 6 * s, hy - 4 * s)], width=5 * s)
    if st["hat"] == "helmet":
        pen.d.chord([(x - 96 * s) * SS, (hy - 130 * s) * SS, (x + 96 * s) * SS, (hy + 30 * s) * SS], 180, 360,
                    fill=K["amber"], outline=K["ink"], width=OUT)
        pen.rect(x - 110 * s, hy - 55 * s, x + 110 * s, hy - 38 * s, K["amber"], r=8 * s)
        pen.text((x, hy - 82 * s), "CR", int(34 * s), K["ink"])
    elif st["hair"] and who == "elder":  # canas a los lados, coronilla despejada
        for sx in (-1, 1):
            pen.ellipse(x + sx * 78 * s, hy - 30 * s, 26 * s, 38 * s, st["hair"])
        pen.d.arc([(x - 60 * s) * SS, (hy - 92 * s) * SS, (x + 60 * s) * SS, (hy - 40 * s) * SS], 200, 340,
                  fill=st["hair"], width=int(10 * s * SS))
    elif st["hair"]:
        pen.d.chord([(x - 92 * s) * SS, (hy - 110 * s) * SS, (x + 92 * s) * SS, (hy + 20 * s) * SS], 185, 355,
                    fill=st["hair"], outline=K["ink"], width=OUT)


# ── Objetos ─────────────────────────────────────────────────────────────────────

def draw_prop(pen: Pen, p: dict, t: float):
    kind = p["kind"]
    dx, dy, sc, _rot = anim_offset(p.get("anim", "none"), t, p.get("delay", 0.0))
    if sc <= 0.03:  # aún no ha aparecido (o es invisible): no dibujar
        return
    s = p.get("scale", 1.0) * sc
    x, y = p.get("x", 0.5) * W + dx, p.get("y", 0.7) * H + dy
    lt = t - p.get("delay", 0.0)
    if kind == "dam":
        top, base, hgt = 120 * s, 520 * s, 300 * s
        pen.poly([(x - base / 2, y), (x - top / 2, y - hgt), (x + top / 2, y - hgt), (x + base / 2, y)], K["dam"])
        pen.poly([(x - top / 2 - 5 * s, y - hgt), (x + top / 2 + 5 * s, y - hgt), (x + top / 2, y - hgt + 22 * s),
                  (x - top / 2, y - hgt + 22 * s)], K["dam2"])
        if p.get("face"):  # la presa con cara (modo humor)
            ex = (-28 * s, 28 * s)
            for e in ex:
                pen.ellipse(x + e, y - hgt * 0.55, 14 * s, 16 * s, K["white"])
                pen.ellipse(x + e + 3 * s, y - hgt * 0.53, 6 * s, 7 * s, K["ink"], outline=False)
            if p.get("face") == "worried":
                pen.d.arc([(x - 25 * s) * SS, (y - hgt * 0.38) * SS, (x + 25 * s) * SS, (y - hgt * 0.24) * SS],
                          200, 340, fill=K["ink"], width=int(6 * s * SS))
                pen.ellipse(x + 70 * s, y - hgt * 0.62 + 20 * math.sin(lt * 3) * s, 8 * s, 13 * s, K["water"])  # sudor
            else:
                pen.d.arc([(x - 25 * s) * SS, (y - hgt * 0.45) * SS, (x + 25 * s) * SS, (y - hgt * 0.3) * SS],
                          20, 160, fill=K["ink"], width=int(6 * s * SS))
        if p.get("cracks"):
            g = ease(lt / 1.2)
            pen.line([(x + 40 * s, y - hgt * 0.15), (x + 20 * s, y - hgt * (0.15 + 0.3 * g)),
                      (x + 55 * s, y - hgt * (0.15 + 0.5 * g))], width=6 * s)
        if p.get("leak"):
            for k in range(6):
                ph = (lt * 1.6 + k / 6) % 1
                pen.ellipse(x + base * 0.25 + 120 * ph * s, y - 30 * s + 60 * ph * ph * s, 12 * s, 16 * s, K["water"])
        if p.get("breach"):
            g = ease(lt / 1.0)
            pen.poly([(x - 20 * s, y - hgt - 2), (x + 30 * s * (1 + g), y - hgt - 2), (x + 60 * s * (1 + g), y + 2),
                      (x - 60 * s * g, y + 2)], K["water"])
    elif kind == "water":
        lvl = p.get("level", 0.6)
        if isinstance(lvl, list):
            lvl = lvl[0] + (lvl[1] - lvl[0]) * ease(lt / p.get("dur", 2.5))
        w, hgt = p.get("w", 700) * s, 300 * s * lvl
        pts = [(x - w / 2, y)]
        for i in range(25):
            px = x - w / 2 + w * i / 24
            pts.append((px, y - hgt + 10 * s * math.sin(px / 40 + lt * 3)))
        pts.append((x + w / 2, y))
        pen.poly(pts, K["water"])
    elif kind == "bulldozer":
        pen.rect(x - 110 * s, y - 120 * s, x + 70 * s, y - 40 * s, K["amber"], r=10 * s)
        pen.rect(x - 60 * s, y - 190 * s, x + 30 * s, y - 120 * s, K["amber"], r=8 * s)
        pen.rect(x - 45 * s, y - 175 * s, x + 15 * s, y - 135 * s, K["sky2"], r=4 * s)
        pen.rect(x - 130 * s, y - 50 * s, x + 90 * s, y, K["ink"], r=25 * s)
        for wx in (-90, -20, 50):
            pen.ellipse(x + wx * s, y - 25 * s, 18 * s, 18 * s, K["grey"])
        pen.poly([(x + 95 * s, y - 130 * s), (x + 130 * s, y - 120 * s), (x + 130 * s, y), (x + 95 * s, y - 10 * s)],
                 K["grey"])
    elif kind == "clock":
        r = 120 * s
        pen.ellipse(x, y, r, r, K["white"])
        for k in range(12):
            a = k / 12 * 2 * math.pi
            pen.line([(x + 0.82 * r * math.sin(a), y - 0.82 * r * math.cos(a)),
                      (x + 0.92 * r * math.sin(a), y - 0.92 * r * math.cos(a))], width=5 * s)
        hh, mm = p.get("time", [11, 57])
        spin = (1 - ease(lt / 1.2)) * 360 * 2
        am = math.radians(mm * 6 + spin)
        ah = math.radians((hh % 12) * 30 + mm * 0.5 + spin / 12)
        pen.line([(x, y), (x + 0.5 * r * math.sin(ah), y - 0.5 * r * math.cos(ah))], width=12 * s)
        pen.line([(x, y), (x + 0.78 * r * math.sin(am), y - 0.78 * r * math.cos(am))], width=7 * s)
        pen.ellipse(x, y, 10 * s, 10 * s, K["ink"], outline=False)
    elif kind == "doc":
        pen.rect(x - 130 * s, y - 170 * s, x + 130 * s, y + 170 * s, K["paper"], r=10 * s)
        pen.text((x, y - 120 * s), p.get("title", "INFORME"), int(38 * s), K["ink"])
        for k in range(6):
            pen.line([(x - 95 * s, y - 60 * s + k * 34 * s), (x + (95 - 40 * (k % 2)) * s, y - 60 * s + k * 34 * s)],
                     fill=K["grey"], width=6 * s)
        if p.get("stamp"):
            g = ease_back((lt - 0.5) / 0.35)
            if g > 0:
                size = 44 * s
                while size > 12 and font("display_bold", int(size * SS)).getlength(p["stamp"]) / SS > 200 * s:
                    size -= 2  # reduce el texto hasta que quepa en el papel
                pen.rect(x - 112 * s * g, y + 60 * s - 40 * s * g, x + 112 * s * g, y + 60 * s + 40 * s * g,
                         (255, 235, 238), r=8 * s)
                pen.text((x, y + 60 * s), p["stamp"], int(size * g), K["red"])
    elif kind == "money":
        pen.ellipse(x, y, 100 * s, 110 * s, (120, 180, 90))
        pen.poly([(x - 35 * s, y - 100 * s), (x + 35 * s, y - 100 * s), (x + 55 * s, y - 150 * s), (x - 55 * s, y - 150 * s)],
                 (120, 180, 90))
        pen.text((x, y + 5 * s), "$", int(110 * s), K["white"], stroke=3)
    elif kind == "house":
        pen.rect(x - 90 * s, y - 130 * s, x + 90 * s, y, K["white"])
        pen.poly([(x - 115 * s, y - 125 * s), (x, y - 220 * s), (x + 115 * s, y - 125 * s)], K["red"])
        pen.rect(x - 25 * s, y - 70 * s, x + 25 * s, y, K["blue"], r=4 * s)
    elif kind == "sign":
        pen.rect(x - 12 * s, y - 160 * s, x + 12 * s, y, (150, 105, 60), outline=False)
        tw = font("display_bold", int(46 * s)).getlength(p.get("text", ""))
        pen.rect(x - tw / 2 - 30 * s, y - 250 * s, x + tw / 2 + 30 * s, y - 150 * s, (205, 160, 100), r=10 * s)
        pen.text((x, y - 200 * s), p.get("text", ""), int(46 * s), K["ink"])
    elif kind == "arrow":
        d = p.get("dir", 1)
        L = 220 * s
        pen.poly([(x - d * L / 2, y - 25 * s), (x + d * L / 4, y - 25 * s), (x + d * L / 4, y - 60 * s),
                  (x + d * L / 2, y), (x + d * L / 4, y + 60 * s), (x + d * L / 4, y + 25 * s), (x - d * L / 2, y + 25 * s)],
                 K["red"])
    elif kind in ("check", "cross"):
        pen.ellipse(x, y, 80 * s, 80 * s, K["green"] if kind == "check" else K["red"])
        if kind == "check":
            pen.line([(x - 38 * s, y), (x - 10 * s, y + 30 * s), (x + 40 * s, y - 30 * s)], fill=K["white"], width=16 * s)
        else:
            pen.line([(x - 32 * s, y - 32 * s), (x + 32 * s, y + 32 * s)], fill=K["white"], width=16 * s)
            pen.line([(x + 32 * s, y - 32 * s), (x - 32 * s, y + 32 * s)], fill=K["white"], width=16 * s)
    elif kind == "magnifier":
        pen.line([(x + 60 * s, y + 60 * s), (x + 150 * s, y + 150 * s)], width=26 * s)
        pen.ellipse(x, y, 85 * s, 85 * s, K["sky2"])
    elif kind == "person":  # otra persona en escena (kid, adult, elder), sin hablar
        draw_character(pen, x, y, 0.62 * s if p.get("who") == "kid" else s, p.get("pose", "idle"),
                       p.get("expr", "neutral"), lt, p.get("face", 1), 0.0, p.get("who", "adult"))
    elif kind == "rock":
        pen.poly([(x - 170 * s, y), (x - 130 * s, y - 120 * s), (x - 30 * s, y - 170 * s), (x + 110 * s, y - 140 * s),
                  (x + 170 * s, y)], (160, 150, 140))
        if p.get("cracks", True):
            g = ease(lt / 0.8)
            for a, b in ((-90, -30), (10, 40), (80, -60)):
                pen.line([(x + a * s, y - 20 * s), (x + (a + 15) * s, y - (20 + 60 * g) * s),
                          (x + b * s, y - (20 + 110 * g) * s)], width=6 * s)
    elif kind == "phone":
        screen_col = K["sky2"] if p.get("screen") else (60, 70, 90)
        pen.rect(x - 70 * s, y - 135 * s, x + 70 * s, y + 135 * s, K["ink"], r=22 * s)
        pen.rect(x - 58 * s, y - 112 * s, x + 58 * s, y + 105 * s, screen_col, r=8 * s, outline=False)
        if p.get("screen"):
            pen.text((x, y), p["screen"], int(30 * s), K["ink"])
    elif kind == "book":
        col = tuple(p["color"]) if p.get("color") else (150, 40, 50)
        pen.rect(x - 110 * s, y - 140 * s, x + 110 * s, y + 140 * s, col, r=8 * s)
        pen.rect(x - 92 * s, y - 140 * s, x - 78 * s, y + 140 * s, K["amber"], outline=False)
        pen.text((x + 10 * s, y - 40 * s), p.get("title", "LIBRO"), int(34 * s), K["amber"])
    elif kind == "encyclopedia":
        cols = ((150, 40, 50), (40, 70, 130), (40, 110, 70))
        for k in range(p.get("n", 5)):
            bx = x - 120 * s + k * 52 * s
            pen.rect(bx, y - 160 * s, bx + 46 * s, y, cols[k % 3], r=4 * s)
            pen.line([(bx + 8 * s, y - 120 * s), (bx + 38 * s, y - 120 * s)], fill=K["amber"], width=5 * s)
    elif kind == "map":
        pts = [(x - 180 * s, y - 120 * s), (x - 60 * s, y - 100 * s), (x + 60 * s, y - 120 * s), (x + 180 * s, y - 100 * s),
               (x + 180 * s, y + 120 * s), (x + 60 * s, y + 100 * s), (x - 60 * s, y + 120 * s), (x - 180 * s, y + 100 * s)]
        pen.poly(pts, K["paper"])
        pen.line([(x - 140 * s, y + 60 * s), (x - 40 * s, y - 20 * s), (x + 40 * s, y + 30 * s), (x + 130 * s, y - 60 * s)],
                 fill=K["red"], width=7 * s)
        pen.text((x + 130 * s, y - 80 * s), "X", int(50 * s), K["red"])
    elif kind == "laptop":
        pen.rect(x - 170 * s, y - 220 * s, x + 170 * s, y - 20 * s, K["ink"], r=12 * s)
        pen.rect(x - 150 * s, y - 200 * s, x + 150 * s, y - 40 * s, K["sky2"], r=4 * s, outline=False)
        pen.poly([(x - 210 * s, y - 20 * s), (x + 210 * s, y - 20 * s), (x + 230 * s, y), (x - 230 * s, y)], K["grey"])
        if p.get("screen"):
            pen.text((x, y - 120 * s), p["screen"], int(36 * s), K["ink"])
    elif kind == "robot":
        bob = 8 * math.sin(lt * 3)
        pen.rect(x - 90 * s, y - 170 * s + bob, x + 90 * s, y - 10 * s + bob, K["grey"], r=26 * s)
        pen.rect(x - 70 * s, y - 300 * s + bob, x + 70 * s, y - 180 * s + bob, K["grey"], r=30 * s)
        pen.line([(x, y - 300 * s + bob), (x, y - 340 * s + bob)], width=6 * s)
        pen.ellipse(x, y - 348 * s + bob, 12 * s, 12 * s, K["red"] if (lt % 1.2) < 0.6 else K["amber"])
        for ex in (-30, 30):
            pen.ellipse(x + ex * s, y - 245 * s + bob, 16 * s, 16 * s, K["sky"])
        pen.line([(x - 26 * s, y - 205 * s + bob), (x + 26 * s, y - 205 * s + bob)], width=6 * s)
    elif kind == "chat":
        txt = p.get("text", "...")
        tw = font("display_bold", 40 * SS).getlength(txt) / SS
        pen.rect(x - tw / 2 - 40 * s, y - 50 * s, x + tw / 2 + 40 * s, y + 50 * s,
                 K["white"] if p.get("user") else K["sky2"], r=30 * s)
        pen.text((x, y), txt, 40, K["ink"])
    elif kind == "chain":  # cadena de eslabones que se unen uno a uno (identidad del canal)
        n = p.get("n", 6)
        labels = p.get("labels", [])
        if p.get("fit", True):  # ocupa ~85 % del ancho, sea cual sea n (máx. escala 2)
            s = min(2.0, (W * 0.85) / (max(n, 2) * 150)) * sc
            x = W / 2 + dx
        gap = 150 * s
        x0 = x - gap * (n - 1) / 2
        for k in range(n):
            g = ease_back((lt - k * p.get("step", 0.45)) / 0.4)
            if g <= 0:
                continue
            cx = x0 + k * gap
            col = K["amber"] if k == p.get("highlight", -1) else K["grey"]
            pen.d.ellipse([(cx - 85 * s * g) * SS, (y - 45 * s * g) * SS, (cx + 85 * s * g) * SS, (y + 45 * s * g) * SS],
                          outline=K["ink"], width=int(30 * s * SS))
            pen.d.ellipse([(cx - 80 * s * g) * SS, (y - 40 * s * g) * SS, (cx + 80 * s * g) * SS, (y + 40 * s * g) * SS],
                          outline=col, width=int(20 * s * SS))
            if k < len(labels) and g > 0.8:
                for j, part in enumerate(labels[k].split(" ", 1)):  # "1966 ELIZA" → año arriba, nombre debajo
                    yy = y + (90 * s + 10 + j * 40 if k % 2 == 0 else -(90 * s + 50) + j * 40)
                    pen.text((cx, yy), part, 34 if j == 0 else 30, K["red"] if j == 0 else K["ink"])
    elif kind == "cake":
        n = p.get("candles", 4)
        pen.rect(x - 160 * s, y - 120 * s, x + 160 * s, y, (240, 200, 210), r=18 * s)
        pen.rect(x - 160 * s, y - 120 * s, x + 160 * s, y - 85 * s, K["white"], r=18 * s)
        for k in range(n):
            cx = x - 90 * s + k * (180 * s / max(1, n - 1))
            pen.rect(cx - 9 * s, y - 190 * s, cx + 9 * s, y - 120 * s, K["sky"], r=4 * s)
            fl = 6 * s * math.sin(lt * 11 + k)
            pen.ellipse(cx + fl * 0.3, y - 205 * s, 10 * s, 18 * s + fl * 0.4, K["amber"], outline=False)
        if p.get("label"):
            pen.text((x, y - 50 * s), p["label"], int(44 * s), K["red"])
    elif kind == "globe":
        r = 140 * s
        pen.ellipse(x, y, r, r, K["water"])
        rot = lt * 40
        for k in range(6):  # meridianos en proyección ortográfica: elipses de semieje r·|sen(longitud)|
            lon = math.radians((rot + k * 30) % 180)
            rx = abs(r * math.cos(lon))
            if rx > 4:
                pen.d.ellipse([(x - rx) * SS, (y - r) * SS, (x + rx) * SS, (y + r) * SS], outline=K["water2"],
                              width=int(4 * s * SS))
        for dy_ in (-60, 0, 60):
            half = math.sqrt(r * r - (dy_ * s) ** 2)
            pen.line([(x - half, y + dy_ * s), (x + half, y + dy_ * s)], fill=K["water2"], width=4 * s)
        for cx, cy, rx, ry in ((-40, -40, 50, 35), (55, 20, 40, 55), (-60, 60, 30, 25)):
            pen.ellipse(x + cx * s + (rot % 40 - 20) * s * 0.3, y + cy * s, rx * s, ry * s, K["green"], outline=False)
        pen.ellipse(x, y, r, r, None)
    elif kind == "crt":  # ordenador antiguo de tubo
        pen.rect(x - 160 * s, y - 280 * s, x + 160 * s, y - 40 * s, (225, 215, 190), r=24 * s)
        pen.rect(x - 125 * s, y - 250 * s, x + 125 * s, y - 80 * s, (30, 60, 40), r=30 * s)
        if (lt % 1.0) < 0.6:
            txt = p.get("screen", "C:\\>_")
            size = 34 * s
            while size > 10 and font("mono_bold", int(size * SS)).getlength(txt) / SS > 210 * s:
                size -= 2
            pen.text((x - 105 * s, y - 165 * s), txt, int(size), (90, 220, 120), anchor="lm", kind="mono_bold")
        pen.rect(x - 60 * s, y - 40 * s, x + 60 * s, y, (205, 195, 170))
        pen.rect(x - 200 * s, y, x + 200 * s, y + 40 * s, (225, 215, 190), r=8 * s)
    elif kind == "landline":
        pen.rect(x - 120 * s, y - 90 * s, x + 120 * s, y, K["red"], r=20 * s)
        pen.ellipse(x, y - 45 * s, 42 * s, 32 * s, K["white"])
        for k in range(10):
            a = k / 10 * 2 * math.pi
            pen.ellipse(x + 28 * s * math.cos(a), y - 45 * s + 20 * s * math.sin(a), 5 * s, 5 * s, K["ink"], outline=False)
        lift = 40 * s * max(0.0, math.sin(lt * 2.5)) if p.get("ring") else 0
        pen.rect(x - 140 * s, y - 135 * s - lift, x + 140 * s, y - 95 * s - lift, K["red"], r=20 * s)
    elif kind == "baby":
        pen.rect(x - 170 * s, y - 120 * s, x + 170 * s, y, (240, 230, 200), r=10 * s)
        for k in range(7):
            bx = x - 150 * s + k * 50 * s
            pen.line([(bx, y - 120 * s), (bx, y - 230 * s)], fill=(200, 170, 120), width=8 * s)
        pen.line([(x - 170 * s, y - 230 * s), (x + 170 * s, y - 230 * s)], fill=(200, 170, 120), width=12 * s)
        bob = 4 * math.sin(lt * 2)
        pen.ellipse(x - 30 * s, y - 150 * s + bob, 55 * s, 50 * s, K["skin"])
        pen.ellipse(x + 50 * s, y - 140 * s + bob, 60 * s, 30 * s, K["sky2"])
        for ex in (-48, -14):
            pen.line([(x + (ex - 8) * s, y - 155 * s + bob), (x + (ex + 8) * s, y - 155 * s + bob)], width=5 * s)
        if p.get("phone"):
            pen.rect(x + 80 * s, y - 210 * s + bob, x + 125 * s, y - 140 * s + bob, K["ink"], r=8 * s)
    elif kind == "crack":
        g = ease(lt / 0.8)
        pts = [(x, y)]
        for k in range(1, 6):
            pts.append((x + (k % 2 * 2 - 1) * 30 * s, y + k * 40 * s * g))
        pen.line(pts, width=8 * s)


def draw_bubble(pen: Pen, text: str, x: float, y: float, t: float, delay: float = 0.3, tail_to=None):
    g = ease_back((t - delay) / 0.4)
    if g <= 0:
        return
    f = font("display_bold", 46 * SS)
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if f.getlength(trial) / SS <= 520:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    bw = max(f.getlength(l) for l in lines) / SS + 70
    bh = len(lines) * 58 + 50
    cx, cy = x, y
    if tail_to:
        pen.poly([(cx - 30, cy + bh / 2 * g - 10), (cx + 30, cy + bh / 2 * g - 10), tail_to], K["white"])
    pen.rect(cx - bw / 2 * g, cy - bh / 2 * g, cx + bw / 2 * g, cy + bh / 2 * g, K["white"], r=34)
    if g > 0.85:
        for i, l in enumerate(lines):
            pen.text((cx, cy - (len(lines) - 1) * 29 + i * 58), l, 46, K["ink"])


def emphasis_words(text: str):
    """'+800 *millones* a la semana' → [('+800', False), ('millones', True), …]. Admite *varias palabras*."""
    out, on = [], False
    for w in text.split():
        start, end = w.startswith("*"), w.endswith("*") and len(w) > 1
        if start:
            on = True
        out.append((w.replace("*", ""), on))
        if end or (start and w.count("*") >= 2):
            on = False
    return [(w, e) for w, e in out if w]


def draw_caption(pen: Pen, text: str, t: float, pos: str = "top"):
    """Texto cinético: las palabras entran con rebote; *palabra* = énfasis en ámbar."""
    words = emphasis_words(text)
    f = font("display_bold", 76 * SS)
    widths = [f.getlength(w) / SS + 26 for w, _ in words]
    total = sum(widths)
    x = W / 2 - total / 2
    y = 110 if pos == "top" else H - 120
    for i, ((w, emph), wd) in enumerate(zip(words, widths)):
        g = ease_back((t - 0.15 - i * 0.09) / 0.35)
        if g <= 0:
            break
        size = int(76 * (0.6 + 0.4 * g))
        pen.text((x + wd / 2 + 4, y + 5), w, size, (0, 0, 0))  # sombra
        pen.text((x + wd / 2, y), w, size, K["amber"] if emph else K["white"], stroke=3)
        x += wd


# ── Generadores ────────────────────────────────────────────────────────────────

def finish(img: Image.Image, cam: dict | None = None, t: float = 0.0, dur: float = 1.0) -> Image.Image:
    """Reduce el lienzo supersampleado. Con cam aplica una cámara virtual: zoom suave [inicio, fin],
    punto de foco [x, y] (0–1) y sacudida {"shake": [t0, duración, amplitud_px]} para impactos."""
    if not cam:
        return img.resize((W, H), Image.LANCZOS)
    z0, z1 = cam.get("zoom", [1.0, 1.0])
    k = t / max(dur, 0.01)
    z = z0 + (z1 - z0) * (k * k * (3 - 2 * k))
    fx, fy = cam.get("focus", [0.5, 0.5])
    w, h = SW / z, SH / z
    cx = min(max(fx * SW, w / 2), SW - w / 2)
    cy = min(max(fy * SH, h / 2), SH - h / 2)
    if cam.get("shake"):
        t0, d, amp = cam["shake"]
        if t0 <= t <= t0 + d:
            decay = 1 - (t - t0) / d
            cx += amp * SS * decay * math.sin(t * 61)
            cy += amp * SS * decay * math.cos(t * 47)
    if z <= 1.0:  # sin margen para sacudir: se amplía un poco para que la sacudida no salga del lienzo
        z = 1.03 if cam.get("shake") else 1.0
        w, h = SW / z, SH / z
    cx = min(max(cx, w / 2), SW - w / 2)
    cy = min(max(cy, h / 2), SH - h / 2)
    box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    return img.resize((W, H), Image.LANCZOS, box=box)


def g_cartoon_scene(p: dict):
    bg = background(p.get("bg", "sky"))
    props = p.get("props", [])
    ch = p.get("character")
    bubble = p.get("bubble")
    caption = p.get("caption")

    cam = p.get("camera", {"zoom": [1.0, 1.045]})
    sky = p.get("bg", "sky") in ("sky", "canyon", "valley")

    def frame(t, dur):
        img = bg.copy()
        pen = Pen(img)
        if sky:
            draw_clouds(pen, t)
        for pr in props:
            if pr.get("layer", "front") == "back":
                draw_prop(pen, pr, t)
        for pr in props:
            if pr.get("layer", "front") != "back":
                draw_prop(pen, pr, t)
        if ch:
            enter = ease(t / 0.8) if ch.get("enter", True) else 1.0  # entra caminando (sin rebote)
            cx = ch.get("x", 0.2) * W + (1 - enter) * (-500 if ch.get("x", 0.2) < 0.5 else 500)
            walk = 1.0 - enter if ch.get("enter", True) else 0.0
            env = p.get("_mouth") or []
            mouth = env[min(len(env) - 1, int(t * FPS))] if env and ch.get("talk", True) else 0.0
            pose, expr, look = character_state(ch, t)
            draw_character(pen, cx, ch.get("y", 0.92) * H, ch.get("scale", 1.0), pose, expr, t, ch.get("face", 1),
                           mouth, ch.get("who", "inspector"), look, walk)
        if bubble:
            bx = bubble.get("x", (ch or {}).get("x", 0.2) + 0.18) * W
            by = bubble.get("y", 0.3) * H
            tail = None
            if ch:
                tail = ((ch.get("x", 0.2) * W) + 60, ch.get("y", 0.92) * H - 430 * ch.get("scale", 1.0))
            draw_bubble(pen, bubble["text"], bx, by, t, bubble.get("delay", 0.3), tail)
        out = finish(img, cam, t, dur)
        if caption:  # capa de pantalla: no le afecta el zoom ni la sacudida de la cámara
            layer = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
            draw_caption(Pen(layer), caption if isinstance(caption, str) else caption["text"], t,
                         "top" if isinstance(caption, str) else caption.get("pos", "top"))
            out = out.convert("RGBA")
            out.alpha_composite(layer.resize((W, H), Image.LANCZOS))
            out = out.convert("RGB")
        return out
    return frame


def g_kinetic_text(p: dict):
    bg = background(p.get("bg", "plain"))
    lines = p.get("lines", [])

    def frame(t, dur):
        img = bg.copy()
        pen = Pen(img)
        n = len(lines)
        for i, line in enumerate(lines):
            g = ease_back((t - i * 0.5) / 0.4)
            if g <= 0:
                continue
            words = emphasis_words(line)
            whole = all(e for _, e in words)
            size = int((110 if whole else 84) * (0.5 + 0.5 * g))
            y = H / 2 + (i - (n - 1) / 2) * 140
            f = font("display_bold", size * SS)
            widths = [f.getlength(w + " ") / SS for w, _ in words]
            x = W / 2 - (sum(widths) - f.getlength(" ") / SS) / 2
            for (w, e), wd in zip(words, widths):
                pen.text((x, y), w, size, K["red"] if e else K["ink"], anchor="lm")
                x += wd
        return finish(img)
    return frame


def g_question_card(p: dict):
    bg = background("plain")

    def frame(t, dur):
        img = bg.copy()
        pen = Pen(img)
        g = ease_back(t / 0.5)
        pen.text((W / 2, 300), "?", int(260 * g), K["red"], stroke=6) if g > 0 else None
        q = p.get("question", "")
        f = font("display_bold", 70 * SS)
        words, lines, cur = q.split(), [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if f.getlength(trial) / SS <= 1500:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
        a = ease((t - 0.6) / 0.6)
        if a > 0:
            for i, l in enumerate(lines):
                pen.text((W / 2, 560 + i * 90 + 30 * (1 - a)), l, 70, K["ink"])
        b = ease_back((t - 1.6) / 0.4)
        if b > 0:
            pen.rect(W / 2 - 360 * b, 900 - 50 * b, W / 2 + 360 * b, 900 + 50 * b, K["white"], r=40)
            if b > 0.8:
                pen.text((W / 2, 900), p.get("sub", "Te leo en los comentarios 👇").replace("👇", "↓"), 48, K["ink"])
        return finish(img)
    return frame


GENERATORS = {"cartoon_scene": g_cartoon_scene, "kinetic_text": g_kinetic_text, "question_card": g_question_card}
