"""Autopruebas rápidas del estudio (sin renderizar vídeo ni cargar Whisper). Ejecutar tras cualquier cambio.

Uso:  .venv/Scripts/python scripts/selftest.py
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SK = ROOT / "skills"
PY = sys.executable
results: list[tuple[str, bool, str]] = []


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test(name):
    def deco(fn):
        try:
            detail = fn() or ""
            results.append((name, True, detail))
        except Exception as exc:  # noqa: BLE001
            results.append((name, False, f"{exc.__class__.__name__}: {exc}\n{traceback.format_exc(limit=2)}"))
        return fn
    return deco


@test("speakable: números, fechas y género")
def _():
    sp = load(SK / "voice-and-audio/scripts/speakable.py", "speakable")
    nums = {21: "veintiuno", 100: "cien", 101: "ciento uno", 1911: "mil novecientos once", 21000: "veintiún mil",
            101000: "ciento un mil", 1_000_000: "un millón", 2_500_000: "dos millones quinientos mil"}
    for n, e in nums.items():
        assert sp.number_to_words(n) == e, f"{n} → {sp.number_to_words(n)}"
    texts = {"el 1 de julio": "el primero de julio", "200 personas": "doscientas personas",
             "21 días": "veintiún días", "21 horas": "veintiuna horas", "las 11:38": "las once y treinta y ocho",
             "60 km/h": "sesenta kilómetros por hora", "un 40%": "un cuarenta por ciento",
             "23.000 habitantes": "veintitrés mil habitantes", "3,5 toneladas": "tres coma cinco toneladas",
             "300 millones de dólares": "trescientos millones de dólares"}
    for t, e in texts.items():
        got = sp.convert(t)[0]
        assert got == e, f"'{t}' → '{got}' (esperado '{e}')"
    return f"{len(nums) + len(texts)} casos"


def seeded_project(tmp: Path) -> Path:
    out = subprocess.run([PY, str(SK / "production-manager/scripts/new_project.py"), str(tmp), "Prueba"],
                         capture_output=True, text=True, check=True).stdout.strip()
    p = Path(out)
    (p / "registers.json").write_text(json.dumps({
        "sources": [{"id": "F01", "reliability": "C"}, {"id": "F02", "reliability": "A"}],
        "claims": [{"id": "C01", "text": "x", "source_ids": ["F01"], "status": "verified"},
                   {"id": "C02", "text": "y", "source_ids": ["F02"], "status": "unverified"}],
        "assets": [{"id": "A001", "license": "CC-BY-NC-4.0", "attribution": "x"},
                   {"id": "A002", "license": "CC-BY-4.0", "attribution": ""}]}), encoding="utf-8")
    b = json.loads((p / "storyboard.json").read_text(encoding="utf-8"))
    b["segments"] = [
        {"id": "S01", "part": "gancho", "narration": "Hola a todos y bienvenidos.", "est_seconds": 2,
         "visual": {"type": "archive_image", "description": "x", "asset_ids": ["A001", "A999"]},
         "transition_out": "fade", "claim_ids": ["C02"]},
        {"id": "S01", "part": "cierre", "narration": "Fin.", "est_seconds": 1,
         "visual": {"type": "map", "description": "y"}, "transition_out": "cut"}]
    (p / "storyboard.json").write_text(json.dumps(b), encoding="utf-8")
    return p


@test("validate.py detecta errores sembrados")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        p = seeded_project(Path(tmp))
        val = load(SK / "production-manager/scripts/validate.py", "validate")
        res = val.validate(p)
        expected = ["fiabilidad C", "CC-BY-NC", "exige texto de atribución", "duplicados", "A999",
                    "transition_out inválida", "'unverified'", "sin generator"]
        missing = [e for e in expected if not any(e in x for x in res["errors"])]
        assert not missing, f"no detectó: {missing}"
        return f"{len(res['errors'])} errores detectados"


@test("license_audit.py bloquea NC y falta de atribución")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        p = seeded_project(Path(tmp))
        r = subprocess.run([PY, str(SK / "youtube-compliance/scripts/license_audit.py"), str(p)],
                           capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 1 and "CC-BY-NC-4.0" in r.stdout and "A999" in r.stdout, r.stdout


@test("script_tools.py check detecta relleno y saludo")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        p = seeded_project(Path(tmp))
        st = load(SK / "documentary-scriptwriter/scripts/script_tools.py", "script_tools")
        issues = st.check(p)
        assert any("bienvenidos" in i for i in issues) and any("saludo" in i for i in issues), issues


@test("commons: normalización de licencias")
def _():
    ca = load(SK / "cinematic-storyboard/scripts/commons_assets.py", "commons_assets")
    cases = {"Public domain": "PD", "CC0": "CC0", "CC BY-SA 4.0": "CC-BY-SA-4.0", "CC BY 2.0": "CC-BY-2.0",
             "CC BY-NC 2.0": "unknown", "CC BY-ND 4.0": "unknown", "No restrictions": "unknown", "": "unknown"}
    for raw, e in cases.items():
        assert ca.normalize_license(raw) == e, f"{raw!r} → {ca.normalize_license(raw)}"
    return f"{len(cases)} casos"


@test("graphics: todos los generadores dibujan un fotograma 1920×1080")
def _():
    from studio.graphics import GENERATORS
    params = {"dam_section": {"show": ["rock", "joints", "dam", "core", "trench", "curtain", "water"],
                              "new": ["seepage", "nofilter", "piping"]},
              "title_card": {"text": "Prueba"},
              "cartoon_scene": {"bg": "canyon", "character": {"pose": "point", "expr": "happy"},
                                "props": [{"kind": "water", "level": [0.3, 0.9]}, {"kind": "dam", "face": "worried", "leak": True},
                                          {"kind": "bulldozer", "anim": "sink"}, {"kind": "clock"}, {"kind": "doc", "stamp": "OJO"},
                                          {"kind": "person", "who": "kid"}, {"kind": "person", "who": "elder"}, {"kind": "rock"},
                                          {"kind": "phone", "screen": "GPS"}, {"kind": "book"}, {"kind": "encyclopedia"},
                                          {"kind": "map"}, {"kind": "laptop", "screen": "IA"}, {"kind": "robot"},
                                          {"kind": "chat", "text": "hola", "user": True},
                                          {"kind": "sign", "text": "+13", "anim": "pop", "delay": 1.0},
                                          {"kind": "chain", "n": 3, "labels": ["a", "b", "c"]}, {"kind": "cake"},
                                          {"kind": "globe"}, {"kind": "crt"}, {"kind": "landline", "ring": True},
                                          {"kind": "baby", "phone": True}],
                                "_mouth": [0.0, 0.5, 1.0], "camera": {"zoom": [1.0, 1.0], "shake": [0.0, 3.0, 40]},
                                "bubble": {"text": "Hola"}, "caption": "Texto *énfasis*"},
              "kinetic_text": {"lines": ["Uno", "*Dos*"]}, "question_card": {"question": "¿Pregunta de prueba?"}, "data_card": {"value": "853", "context": "x"},
              "countdown": {"start": "T-00:10"}, "timeline": {"events": [{"date": "1", "label": "a"},
                                                                         {"date": "2", "label": "b"}]},
              "map_point": {"at": [47.27, -122.55], "label": "x"}, "map_route": {"from": [4.96, -74.9], "to": [4.9, -75.3]},
              "chart_bar": {"x": ["a", "b"], "series": [{"label": "s", "values": [1, 2]}]},
              "chart_line": {"x": ["a", "b", "c"], "series": [{"label": "s", "values": [1, 3, 2]}]}}
    for k, fn in GENERATORS.items():
        frame = fn(params[k])
        for t in (0.0, 1 / 30, 0.05, 0.5, 1.0, 1.0 + 1 / 30, 2.9):  # incluye el primer fotograma de cada animación
            im = frame(t, 3.0)
        assert im.size == (1920, 1080), k
    return f"{len(GENERATORS)} generadores"


@test("modalidad dinámica: whip en el montaje, pausas más cortas y voz enérgica")
def _():
    from studio import edit, voice
    assert edit.OVERLAP["whip"][0] == "slideleft"
    assert "atempo=1.06" in voice.post_chain({}, "dinamico") and "atempo" not in voice.post_chain({}, "documental")
    val = load(SK / "production-manager/scripts/validate.py", "validate")
    assert "cartoon" in val.VISUAL_TYPES and "pregunta" in val.PARTS


@test("subtítulos: alineación y reglas de formato")
def _():
    from studio.subtitles import align, build_cues
    words = "El 7 de noviembre de 1940, un puente de acero empezó a retorcerse como si fuera de goma.".split()
    asr = [(w, i * 0.4, i * 0.4 + 0.35) for i, w in enumerate(words) if i != 5]  # falta una palabra
    al = align(words, asr, 8.0)
    assert len(al) == len(words) and all(al[i][1] <= al[i + 1][1] for i in range(len(al) - 1))
    cues = build_cues(al)
    for c in cues:
        assert all(len(line) <= 42 for line in c["text"].split("\n")), c
        assert c["end"] > c["start"]
    assert cues[0]["text"].endswith("1940,"), cues[0]["text"]
    long = "La UNESCO recomendó no usar estas herramientas en clase antes de los 13 años y además otra cosa".split()
    for c in build_cues([(w, i * 0.3, i * 0.3 + 0.25) for i, w in enumerate(long)]):
        assert all(len(line) <= 42 for line in c["text"].splitlines()), c["text"]
    return f"{len(cues)} subtítulos"


@test("edit: caja Ken Burns dentro de la imagen")
def _():
    from studio.edit import ken_burns_box
    for m in ("ken_burns_in", "ken_burns_out", "pan_left", "pan_right", "static"):
        for p in (0, 0.5, 1):
            x0, y0, x1, y1 = ken_burns_box(m, p, 2880, 1620)
            assert -0.01 <= x0 and -0.01 <= y0 and x1 <= 2880.01 and y1 <= 1620.01, (m, p)


@test("analyze.py: diagnósticos")
def _():
    an = load(SK / "youtube-analytics/scripts/analyze.py", "analyze")
    med = {"impressions": 40000, "ctr": 6, "avg_pct_viewed": 0.46, "subs_per_1k": 12}
    d = an.diagnose({"impressions": 40000, "ctr": 9.5, "avg_pct_viewed": 0.25, "subs_per_1k": 6}, med)
    assert d[0].startswith("PROMESA ROTA"), d


@test("approve.py: las puertas se abren en orden")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        p = seeded_project(Path(tmp))
        A = str(SK / "production-manager/scripts/approve.py")
        run = lambda *a: subprocess.run([PY, A, str(p), *a], capture_output=True, text=True, encoding="utf-8").returncode  # noqa: E731
        def set_stage(n):
            d = json.loads((p / "project.json").read_text(encoding="utf-8")); d["stage"] = n
            (p / "project.json").write_text(json.dumps(d), encoding="utf-8")
        assert run("delivery", "approved", "x") == 1, "entrega aprobada sin guion"
        assert run("script", "approved", "x") == 1, "guion aprobado antes de la etapa 5"
        set_stage(5); assert run("script", "approved", "sí — ok") == 0
        assert run("delivery", "approved", "x") == 1, "entrega aprobada antes de la etapa 15"
        set_stage(15); assert run("delivery", "approved", "x") == 0
        assert run("publish", "approved", "x") == 0
        assert run("script", "rejected", "cambiar", "--back", "4") == 0


def main() -> int:
    width = max(len(n) for n, _, _ in results)
    for name, ok, detail in results:
        print(f"{'OK ' if ok else 'XX '} {name:<{width}}  {detail.splitlines()[0] if ok and detail else ''}")
        if not ok:
            print("    " + detail.replace("\n", "\n    "))
    fails = sum(1 for _, ok, _ in results if not ok)
    print(f"\n{len(results) - fails}/{len(results)} pruebas superadas")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
