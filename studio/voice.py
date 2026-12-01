"""Etapa 8: narración por segmento con TTS local (Kokoro o Piper).

Genera audio/voice/<ID>.wav (48 kHz mono, −16 LUFS, silencios de borde recortados).
Usa build/narration_tts.json si existe (texto revisado a mano); si no, lo crea con speakable.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import time
import wave
from pathlib import Path

from .common import LIBRARY, ROOT, Project, run_ffmpeg

SPEAKABLE = ROOT / "skills" / "voice-and-audio" / "scripts" / "speakable.py"


def _speakable():
    spec = importlib.util.spec_from_file_location("speakable", SPEAKABLE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def tts_texts(project: Project, refresh: bool = False) -> dict[str, str]:
    path = project.path("build", "narration_tts.json")
    seg_ids = [s["id"] for s in project.segments]
    if path.exists() and not refresh:
        data = {r["id"]: r["tts_text"] for r in json.loads(path.read_text(encoding="utf-8"))}
        missing = [i for i in seg_ids if i not in data]
        if not missing:
            return data
        print(f"narration_tts.json no tiene {missing}; se regenera")
    sp = _speakable()
    rows = []
    for s in project.segments:
        text, warns = sp.convert(s["narration"])
        rows.append({"id": s["id"], "tts_text": text, "warnings": warns})
        for w in warns:
            print(f"  aviso {s['id']}: {w}")
    project.write("build/narration_tts.json", rows)
    return {r["id"]: r["tts_text"] for r in rows}


#: Procesado "voz de radio": tono −3 % sin cambiar el tempo, cuerpo en graves, menos dureza y sibilancia,
#: compresión suave. Pensado para dar calidez y cercanía a la voz sintética.
WARM_CHAIN = ("asetrate=24000*0.97,aresample=24000,atempo=1.0309,"
              "equalizer=f=140:t=q:w=1.0:g=2.5,equalizer=f=320:t=q:w=1.2:g=-1.0,"
              "equalizer=f=3200:t=q:w=1.4:g=-1.5,equalizer=f=7500:t=q:w=2.0:g=-2.5,"
              "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=160:makeup=1.5")


#: Modalidad dinámica: un 6 % más rápida (sin cambiar el tono) y más presencia en medios-agudos.
ENERGY_CHAIN = "atempo=1.06,equalizer=f=2800:t=q:w=1.2:g=2.5,equalizer=f=180:t=q:w=1.0:g=-1.5"
# Shorts: más rápida, más presencia y algo de compresión para que "empuje" (voice.style = "short")
SHORT_CHAIN = ("atempo=1.16,acompressor=threshold=-20dB:ratio=3:attack=5:release=60,"
               "equalizer=f=3000:t=q:w=1.2:g=3,equalizer=f=160:t=q:w=1.0:g=-1")


def post_chain(cfg: dict, mode: str = "documental") -> str:
    parts = [EDGE_TRIM]
    if cfg.get("warm"):
        parts.append(WARM_CHAIN)
    if cfg.get("style") == "short":
        parts.append(SHORT_CHAIN)
    elif mode == "dinamico" or cfg.get("style") == "dinamico":
        parts.append(ENERGY_CHAIN)
    parts.append("loudnorm=I=-16:TP=-1.5:LRA=11")
    return ",".join(parts)


def blend_style(kokoro, mix: dict[str, float]):
    """Mezcla ponderada de estilos de voz Kokoro, p. ej. {"em_alex": 0.7, "am_michael": 0.3}."""
    total = sum(mix.values())
    return sum(kokoro.get_voice_style(v) * (w / total) for v, w in mix.items()).astype("float32")


class Engine:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.kind = cfg.get("engine", "kokoro")
        if self.kind == "kokoro":
            from kokoro_onnx import Kokoro
            self.k = Kokoro(str(LIBRARY / "voices" / "kokoro" / "kokoro-v1.0.onnx"),
                            str(LIBRARY / "voices" / "kokoro" / "voices-v1.0.bin"))
        elif self.kind == "piper":
            from piper import PiperVoice
            self.p = PiperVoice.load(str(LIBRARY / "voices" / "piper" / f"{cfg['voice']}.onnx"))
        else:
            raise ValueError(f"Motor de voz no soportado para síntesis: {self.kind}")

    def synth(self, text: str, out: Path) -> None:
        if self.kind == "kokoro":
            import soundfile as sf
            voice = self.cfg.get("voice", "em_alex")
            if isinstance(voice, dict):  # mezcla de estilos, p. ej. {"em_alex": 0.7, "am_michael": 0.3}
                voice = blend_style(self.k, voice)
            samples, sr = self.k.create(text, voice=voice,
                                        speed=float(self.cfg.get("speed", 0.95)), lang=self.cfg.get("lang", "es"))
            sf.write(str(out), samples, sr)
        else:
            with wave.open(str(out), "wb") as wf:
                self.p.synthesize_wav(text, wf)


EDGE_TRIM = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,"
             "areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.08,areverse")


def run(project: Project, only: list[str] | None = None, refresh_text: bool = False) -> list[dict]:
    cfg = project.meta.get("voice", {"engine": "kokoro", "voice": "em_alex"})
    out_dir = project.path("audio", "voice")
    out_dir.mkdir(parents=True, exist_ok=True)
    if cfg.get("engine") == "human":
        missing = [s["id"] for s in project.segments if not (out_dir / f"{s['id']}.wav").exists()]
        if missing:
            raise FileNotFoundError(f"Voz humana: faltan las grabaciones {missing} en {out_dir}")
        for s in project.segments:  # limpiar y normalizar la grabación en su sitio
            src = out_dir / f"{s['id']}.wav"
            tmp = out_dir / f"{s['id']}.tmp.wav"
            run_ffmpeg(["-i", src, "-af", "highpass=f=80,afftdn=nf=-25," + EDGE_TRIM +
                        ",loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", 48000, "-ac", 1, tmp])
            tmp.replace(src)
        return []
    texts = tts_texts(project, refresh_text)
    if cfg.get("engine") in EXTERNAL:
        return run_external(project, cfg, texts, only)
    engine = Engine(cfg)
    report = []
    raw = project.path("build", "voice_raw")
    raw.mkdir(parents=True, exist_ok=True)
    for s in project.segments:
        if only and s["id"] not in only:
            continue
        t0 = time.perf_counter()
        tmp = raw / f"{s['id']}.wav"
        engine.synth(texts[s["id"]], tmp)
        final = out_dir / f"{s['id']}.wav"
        chain = post_chain(cfg, project.meta.get("mode", "documental"))
        run_ffmpeg(["-i", tmp, "-af", chain, "-ar", 48000, "-ac", 1, final])
        with wave.open(str(final)) as w:
            dur = w.getnframes() / w.getframerate()
        est = s.get("est_seconds") or 0
        flag = " ⚠ revisar (difiere >30 % de est_seconds)" if est and abs(dur - est) / est > 0.3 else ""
        print(f"  {s['id']}: {dur:5.1f}s (est. {est}s) en {time.perf_counter() - t0:4.1f}s{flag}")
        report.append({"id": s["id"], "seconds": round(dur, 2), "est_seconds": est})
    project.log(8, f"Voz generada ({cfg.get('engine')}/{cfg.get('voice')}) para {len(report)} segmentos", "done")
    return report


#: Motores neuronales que viven en su propio entorno virtual (dependencias pesadas e incompatibles entre sí).
EXTERNAL = {"qwen": ROOT / ".venv-qwen", "chatterbox": ROOT / ".venv-chatterbox"}
DEFAULT_REF = LIBRARY / "voices" / "reference" / "kokoro_em_alex_ref.wav"


def run_external(project: Project, cfg: dict, texts: dict[str, str], only: list[str] | None) -> list[dict]:
    """Genera la voz con un motor neuronal en su venv (reanudable) y la posprocesa como el resto."""
    import hashlib
    import subprocess

    kind = cfg["engine"]
    py = EXTERNAL[kind] / "Scripts" / "python.exe"
    if not py.exists():
        raise FileNotFoundError(f"Falta el entorno {EXTERNAL[kind]}. Ver documentation/FASE-7-8-piloto.md")
    ref = Path(cfg.get("ref_audio") or DEFAULT_REF)
    if not ref.is_absolute():
        ref = ROOT / ref
    ref_text_file = ref.with_suffix(".txt")
    opts = cfg.get("options", {})
    raw = project.path("build", f"voice_raw_{kind}")
    raw.mkdir(parents=True, exist_ok=True)
    items = []
    for s in project.segments:
        sig = hashlib.sha1(json.dumps([texts[s["id"]], kind, opts, str(ref)], ensure_ascii=False).encode()).hexdigest()[:10]
        out = raw / f"{s['id']}_{sig}.wav"
        if only and s["id"] in only and out.exists():
            out.unlink()
        items.append({"id": s["id"], "text": texts[s["id"]], "out": str(out)})
    jobs = {"ref_audio": str(ref), "ref_text": ref_text_file.read_text(encoding="utf-8") if ref_text_file.exists() else "",
            "lang": cfg.get("lang", "es"), "options": opts, "items": items}
    jobs_path = project.write(f"build/tts_jobs_{kind}.json", jobs)
    t0 = time.perf_counter()
    env = {**__import__("os").environ, "PYTHONIOENCODING": "utf-8", "HF_HUB_DISABLE_SYMLINKS_WARNING": "1"}
    proc = subprocess.Popen([str(py), str(ROOT / "studio" / "tts_worker.py"), kind, str(jobs_path)],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace", env=env)
    for line in proc.stdout:
        if line.startswith(f"[{kind}]"):
            print("  " + line.rstrip(), flush=True)
    if proc.wait() != 0:
        raise RuntimeError(f"El trabajador {kind} falló (código {proc.returncode}). Revisa la salida anterior.")
    out_dir = project.path("audio", "voice")
    out_dir.mkdir(parents=True, exist_ok=True)
    chain = post_chain(cfg, project.meta.get("mode", "documental"))
    report = []
    for it, s in zip(items, project.segments):
        final = out_dir / f"{s['id']}.wav"
        run_ffmpeg(["-i", it["out"], "-af", chain, "-ar", 48000, "-ac", 1, final])
        with wave.open(str(final)) as w:
            dur = w.getnframes() / w.getframerate()
        report.append({"id": s["id"], "seconds": round(dur, 2), "est_seconds": s.get("est_seconds")})
    total = sum(r["seconds"] for r in report)
    print(f"  {len(report)} segmentos · {total / 60:.1f} min de voz · {(time.perf_counter() - t0) / 60:.0f} min de proceso")
    project.log(8, f"Voz generada ({kind}) para {len(report)} segmentos, {total / 60:.1f} min", "done")
    return report


if __name__ == "__main__":
    run(Project(sys.argv[1]))
