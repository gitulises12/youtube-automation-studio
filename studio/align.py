"""Tiempos por palabra (texto exacto del guion anclado a la voz) y pulsos de la música.

Uso:  .venv/Scripts/python -m studio.align <proyecto>
Escribe build/words.json ([{id, seg, text, start, end}] en segundos absolutos del vídeo) y, si la mezcla usa
música, build/beats.json (tiempos de pulso). Lo usan los shorts de HyperFrames para animar en la palabra exacta.
"""
from __future__ import annotations

import difflib
import json
import re
import subprocess
import sys
import unicodedata

import numpy as np

from .common import LIBRARY, Project, tool

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", w.lower()).encode("ascii", "ignore").decode())


def _pcm16k(path) -> np.ndarray:
    pcm = subprocess.run([tool("ffmpeg"), "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.int16).astype(np.float32) / 32768


def words(project: Project, model_name: str = "small") -> list[dict]:
    from faster_whisper import WhisperModel
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    tl = {r["id"]: r for r in project.read("build/timeline.json")}
    out = []
    for seg in project.segments:
        audio = _pcm16k(project.path("audio", "voice", f"{seg['id']}.wav"))
        parts, _ = model.transcribe(audio, language="es", beam_size=5, word_timestamps=True)
        heard = [w for p in parts for w in p.words]
        script = seg["narration"].split()
        sm = difflib.SequenceMatcher(a=[_norm(x) for x in script], b=[_norm(x.word) for x in heard], autojunk=False)
        times: list = [None] * len(script)
        for blk in sm.get_matching_blocks():
            for k in range(blk.size):
                x = heard[blk.b + k]
                times[blk.a + k] = (x.start, x.end)
        i, total = 0, tl[seg["id"]]["voice"]
        while i < len(script):  # huecos (cifras leídas, p. ej. "cien" ↔ "100"): reparto lineal entre anclas
            if times[i] is None:
                j = i
                while j < len(script) and times[j] is None:
                    j += 1
                t0 = times[i - 1][1] if i > 0 else (heard[0].start if heard else 0.0)
                t1 = times[j][0] if j < len(script) else (heard[-1].end if heard else total)
                step = (t1 - t0) / (j - i)
                for k in range(j - i):
                    times[i + k] = (t0 + k * step, t0 + (k + 1) * step)
                i = j
            i += 1
        base = tl[seg["id"]]["start"]
        for txt, (a, b) in zip(script, times):
            out.append({"id": f"w{len(out)}", "seg": seg["id"], "text": txt, "start": round(base + a, 3), "end": round(base + b, 3)})
    project.write("build/words.json", out)
    return out


def beats(project: Project) -> list[float]:
    """Pulsos de la pista musical tal como suena en la mezcla (la música arranca en 0)."""
    import librosa
    tags = {(s.get("audio") or {}).get("music") for s in project.segments} - {None}
    cat = json.loads((LIBRARY / "music" / "catalog.json").read_text(encoding="utf-8"))
    entry = next((c for c in cat if c["tag"] in tags and c.get("real")), None) or next((c for c in cat if c["tag"] in tags), None)
    if not entry:
        return []
    y, sr = librosa.load(str(LIBRARY / "music" / entry["file"]), sr=22050, mono=True)
    _, frames = librosa.beat.beat_track(y=y, sr=sr)
    total = sum(r["duration"] for r in project.read("build/timeline.json"))
    out = [round(float(t), 3) for t in librosa.frames_to_time(frames, sr=sr) if t < total]
    project.write("build/beats.json", out)
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    p = Project(argv[0])
    w = words(p)
    b = beats(p)
    print(f"{len(w)} palabras · {len(b)} pulsos")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
