"""Etapa 11: subtítulos con el texto EXACTO del guion y tiempos alineados al audio.

faster-whisper (small, int8, CPU) da marcas por palabra sobre cada WAV de voz; las palabras del guion
se alinean con difflib y las no emparejadas se interpolan. El audio se decodifica con FFmpeg
(la versión instalada de PyAV es incompatible con faster-whisper 1.2.1).
"""
from __future__ import annotations

import difflib
import re
import subprocess
import sys
import unicodedata

import numpy as np

from .common import Project, build_timeline, tool

MAX_LINE = 42
MAX_CUE_S = 7.0
MIN_CUE_S = 1.0
WEAK_END = {"el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "a", "al", "en", "y", "e",
            "o", "que", "por", "con", "para", "su", "sus", "lo", "se", "sin", "sobre", "entre", "como"}


def norm(w: str) -> str:
    w = unicodedata.normalize("NFKD", w.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in w if not unicodedata.combining(c)))


def load_audio(path, sr=16000) -> np.ndarray:
    raw = subprocess.run([tool("ffmpeg"), "-nostdin", "-loglevel", "error", "-i", str(path), "-f", "f32le",
                          "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def align(script_words: list[str], asr: list[tuple[str, float, float]], seg_dur: float) -> list[tuple[str, float, float]]:
    a = [norm(w) for w in script_words]
    b = [norm(w) for w, _, _ in asr]
    times: list[tuple[float, float] | None] = [None] * len(a)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            _, s, e = asr[blk.b + k]
            times[blk.a + k] = (s, e)
    # interpolar huecos entre anclas conocidas
    known = [i for i, t in enumerate(times) if t]
    if not known:
        step = seg_dur / max(1, len(a))
        return [(w, i * step, (i + 1) * step) for i, w in enumerate(script_words)]
    i = 0
    while i < len(a):
        if times[i]:
            i += 1
            continue
        j = i
        while j < len(a) and not times[j]:
            j += 1
        t0 = times[i - 1][1] if i > 0 else 0.0
        t1 = times[j][0] if j < len(a) else max(t0 + 0.3 * (j - i), asr[-1][2] if asr else seg_dur)
        step = (t1 - t0) / (j - i)
        for k in range(i, j):
            times[k] = (t0 + (k - i) * step, t0 + (k - i + 1) * step)
        i = j
    return [(w, s, e) for w, (s, e) in zip(script_words, times)]


def split_lines(text: str) -> str:
    if len(text) <= MAX_LINE:
        return text
    words, best, best_score = text.split(), text, 1e9
    for k in range(1, len(words)):
        l1, l2 = " ".join(words[:k]), " ".join(words[k:])
        if len(l1) > MAX_LINE or len(l2) > MAX_LINE:
            continue
        score = abs(len(l1) - len(l2)) + (15 if words[k - 1].lower().strip(",.;:") in WEAK_END else 0)
        if score < best_score:
            best, best_score = f"{l1}\n{l2}", score
    return best


def build_cues(words: list[tuple[str, float, float]]) -> list[dict]:
    cues, cur = [], []

    def flush():
        if cur:
            cues.append({"words": list(cur)})
            cur.clear()

    for w in words:
        text = " ".join(x[0] for x in cur + [w])
        too_long = len(text) > 2 * MAX_LINE - 4 or (cur and w[2] - cur[0][1] > MAX_CUE_S)
        if too_long:
            # preferir cortar tras una coma o punto dentro del subtítulo actual (si deja ≥3 palabras)
            carry = []
            cut = max((k for k in range(3, len(cur)) if re.search(r"[,;:.!?…]$", cur[k - 1][0])), default=None)
            if cut is not None:
                carry = cur[cut:]
                del cur[cut:]
            # y nunca terminar en palabra débil
            while len(cur) > 2 and cur[-1][0].lower().strip(",.;:") in WEAK_END:
                carry.insert(0, cur.pop())
            flush()
            cur.extend(carry)
        cur.append(w)
        if re.search(r"[.!?…]$", w[0]) and len(" ".join(x[0] for x in cur)) > 25:
            flush()
    flush()
    def fits(ws):
        return all(len(line) <= MAX_LINE for line in split_lines(" ".join(x[0] for x in ws)).split("\n"))

    def split_cue(ws):
        """Si no cabe en 2 líneas de ≤42, se parte en dos subtítulos (por la mejor pausa) y se repite."""
        if fits(ws) or len(ws) < 2:
            return [ws]
        best = min(range(1, len(ws)), key=lambda k: (not fits(ws[:k]) or not fits(ws[k:]),
                                                      0 if re.search(r"[,;:.]$", ws[k - 1][0]) else 1,
                                                      abs(len(" ".join(x[0] for x in ws[:k])) -
                                                          len(" ".join(x[0] for x in ws[k:])))))
        return split_cue(ws[:best]) + split_cue(ws[best:])

    out = []
    for c in cues:
        for ws in split_cue(c["words"]):
            out.append({"start": ws[0][1], "end": ws[-1][2] + 0.15, "text": split_lines(" ".join(x[0] for x in ws))})
    for i, c in enumerate(out):
        nxt = out[i + 1]["start"] if i + 1 < len(out) else None
        if c["end"] - c["start"] < MIN_CUE_S:
            c["end"] = c["start"] + MIN_CUE_S
        if nxt is not None and c["end"] > nxt - 0.04:
            c["end"] = nxt - 0.04
    return out


def ts(t: float, sep=",") -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def run(project: Project, model_name: str = "small") -> dict:
    from faster_whisper import WhisperModel
    timeline = build_timeline(project)
    segs = {s["id"]: s for s in project.segments}
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    cues, matched, total_words = [], 0, 0
    for r in timeline:
        script_words = segs[r["id"]]["narration"].split()
        result, _ = model.transcribe(load_audio(project.path("audio", "voice", f"{r['id']}.wav")),
                                     language="es", word_timestamps=True, beam_size=5)
        asr = [(w.word.strip(), w.start, w.end) for s in result for w in (s.words or [])]
        aligned = align(script_words, asr, r["voice"])
        sm = difflib.SequenceMatcher(None, [norm(w) for w in script_words], [norm(w) for w, _, _ in asr],
                                     autojunk=False)
        matched += sum(b.size for b in sm.get_matching_blocks())
        total_words += len(script_words)
        for c in build_cues(aligned):
            c["start"] += r["start"]
            c["end"] = min(c["end"] + r["start"], r["start"] + r["duration"])
            cues.append(c)
    for i in range(len(cues) - 1):  # sin solapes entre segmentos
        cues[i]["end"] = min(cues[i]["end"], cues[i + 1]["start"] - 0.04)
    out_dir = project.path("subtitles")
    out_dir.mkdir(exist_ok=True)
    srt = "\n".join(f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n{c['text']}\n" for i, c in enumerate(cues, 1))
    (out_dir / "es.srt").write_text(srt, encoding="utf-8")
    vtt = "WEBVTT\n\n" + "\n".join(f"{ts(c['start'], '.')} --> {ts(c['end'], '.')}\n{c['text']}\n" for c in cues)
    (out_dir / "es.vtt").write_text(vtt, encoding="utf-8")
    rate = matched / max(1, total_words)
    print(f"  {len(cues)} subtítulos · palabras ancladas al audio: {rate:.0%} (el resto, interpoladas)")
    project.log(11, f"Subtítulos: {len(cues)} cues, anclaje {rate:.0%}", "done")
    return {"cues": len(cues), "anchored": rate}


if __name__ == "__main__":
    run(Project(sys.argv[1]))
