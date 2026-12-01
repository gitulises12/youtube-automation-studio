"""Utilidades compartidas del motor: rutas, FFmpeg, proyectos, paleta y línea de tiempo."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "library"
FONTS = LIBRARY / "fonts"
W, H, FPS = 1920, 1080, 30

PALETTE = {
    "carbon": (20, 23, 28), "paper": (232, 228, 218), "amber": (242, 169, 0),
    "red": (200, 16, 46), "blueprint": (31, 78, 121), "muted": (91, 98, 112),
}
FONT_FILES = {
    "display": "IBMPlexSansCondensed-SemiBold.ttf", "display_bold": "IBMPlexSansCondensed-Bold.ttf",
    "body": "IBMPlexSansCondensed-Regular.ttf", "mono": "IBMPlexMono-Regular.ttf",
    "mono_bold": "IBMPlexMono-Medium.ttf",
}


@lru_cache(maxsize=None)
def tool(name: str) -> str:
    """Localiza ffmpeg/ffprobe aunque el PATH del shell no se haya recargado tras winget."""
    found = shutil.which(name)
    if found:
        return found
    pkgs = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    for hit in pkgs.glob(f"*/*/bin/{name}.exe"):
        return str(hit)
    raise FileNotFoundError(f"No se encuentra {name}. Instálalo con: winget install Gyan.FFmpeg")


def run_ffmpeg(args: list[str], quiet: bool = True) -> subprocess.CompletedProcess:
    cmd = [tool("ffmpeg"), "-hide_banner", "-nostdin", "-y"]
    if quiet:
        cmd += ["-loglevel", "error"]
    proc = subprocess.run(cmd + [str(a) for a in args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg falló:\n{' '.join(cmd + [str(a) for a in args])[:600]}\n{proc.stderr[-1500:]}")
    return proc


def ffmpeg_stderr(args: list[str]) -> str:
    """Ejecuta FFmpeg devolviendo stderr completo (para filtros de medición: loudnorm, blackdetect)."""
    proc = subprocess.run([tool("ffmpeg"), "-hide_banner", "-nostdin"] + [str(a) for a in args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.stderr


def probe(path: Path) -> dict:
    out = subprocess.run([tool("ffprobe"), "-v", "error", "-print_format", "json", "-show_format",
                          "-show_streams", str(path)], capture_output=True, text=True, encoding="utf-8")
    if out.returncode != 0:
        raise RuntimeError(f"ffprobe no puede leer {path}: {out.stderr}")
    return json.loads(out.stdout)


def duration(path: Path) -> float:
    return float(probe(path)["format"]["duration"])


def font(kind: str, size: int):
    from PIL import ImageFont
    return ImageFont.truetype(str(FONTS / FONT_FILES[kind]), max(1, int(size)))  # las animaciones pasan por tamaño 0


class Project:
    """Acceso a los archivos de un proyecto."""

    def __init__(self, folder: str | Path):
        self.dir = Path(folder).resolve()
        if not (self.dir / "project.json").exists():
            raise FileNotFoundError(f"No es un proyecto (falta project.json): {self.dir}")

    def path(self, *parts) -> Path:
        return self.dir.joinpath(*parts)

    def read(self, name: str) -> dict | list:
        return json.loads(self.path(name).read_text(encoding="utf-8-sig"))

    def write(self, name: str, data) -> Path:
        p = self.path(name)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return p

    @property
    def meta(self) -> dict:
        return self.read("project.json")

    @property
    def board(self) -> dict:
        return self.read("storyboard.json")

    @property
    def segments(self) -> list[dict]:
        return self.board.get("segments", [])

    @property
    def assets(self) -> dict:
        return {a["id"]: a for a in self.read("registers.json").get("assets", [])}

    def log(self, stage: int, event: str, status: str | None = None) -> None:
        import datetime as dt
        meta = self.meta
        today = dt.date.today().isoformat()
        meta.setdefault("log", []).append({"date": today, "stage": stage, "event": event})
        if status:
            meta["stages"].setdefault(str(stage), {})["status"] = status
            meta["stages"][str(stage)]["updated"] = today
            # avanzar el contador, pero nunca cruzar una puerta humana (5: guion, 15: entrega)
            # solo avanza si se completa la etapa ACTUAL (completar una posterior, p. ej. adelantar las
            # miniaturas, no debe saltarse las intermedias)
            if status == "done" and stage not in (5, 15) and stage == meta.get("stage", 1):
                nxt = stage + 1
                while meta["stages"].get(str(nxt), {}).get("status") == "done" and nxt not in (5, 15):
                    nxt += 1
                meta["stage"] = nxt
        self.write("project.json", meta)


PAUSE_DEFAULT = 0.35
PAUSE_AFTER = {"dip_to_black": 0.9, "crossfade": 0.5, "whip": 0.3, "cut": PAUSE_DEFAULT}


def build_timeline(project: Project) -> list[dict]:
    """Duración real de cada segmento = voz + pausa según la transición. Se guarda en build/timeline.json."""
    rows, t = [], 0.0
    pause_k = 0.6 if project.meta.get("mode") == "dinamico" else 1.0  # ritmo más ágil en la modalidad dinámica
    for seg in project.segments:
        wav = project.path("audio", "voice", f"{seg['id']}.wav")
        if not wav.exists():
            raise FileNotFoundError(f"Falta la voz de {seg['id']} ({wav}). Ejecuta: python -m studio voice")
        voice = duration(wav)
        pause = seg.get("pause_after", PAUSE_AFTER.get(seg.get("transition_out", "cut"), PAUSE_DEFAULT) * pause_k)
        dur = round(voice + pause, 3)
        rows.append({"id": seg["id"], "start": round(t, 3), "voice": round(voice, 3), "duration": dur,
                     "transition_out": seg.get("transition_out", "cut")})
        t += dur
    project.write("build/timeline.json", rows)
    return rows
