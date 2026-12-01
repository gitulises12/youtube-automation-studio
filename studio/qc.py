"""Control de calidad técnico de export/final.mp4 → reports/qc.md + fotogramas en build/qc/."""
from __future__ import annotations

import json
import re
import sys

from .common import Project, ffmpeg_stderr, probe, run_ffmpeg


def run(project: Project) -> dict:
    final = project.path("export", "final.mp4")
    info = probe(final)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    num, den = map(int, v["r_frame_rate"].split("/"))
    timeline = project.read("build/timeline.json")
    expected = sum(r["duration"] for r in timeline)
    checks = []

    def check(name, ok, detail):
        checks.append((name, ok, detail))

    want = tuple(project.meta.get("resolution") or (1920, 1080))  # shorts: 1080x1920
    check("Resolución", (int(v["width"]), int(v["height"])) == want, f"{v['width']}x{v['height']}")
    check("FPS", abs(num / den - 30) < 0.01, f"{num / den:.2f}")
    check("Códec de vídeo", v["codec_name"] == "h264" and v.get("pix_fmt") == "yuv420p",
          f"{v['codec_name']} {v.get('profile', '')} {v.get('pix_fmt')}")
    check("Audio", bool(a) and a["codec_name"] == "aac" and a.get("sample_rate") == "48000",
          f"{a['codec_name']} {a.get('sample_rate')} Hz" if a else "sin audio")
    check("Duración", abs(dur - expected) <= 0.5, f"{dur:.2f}s (esperado {expected:.2f}s)")
    if a:
        err = ffmpeg_stderr(["-i", final, "-vn", "-af", "loudnorm=I=-14:TP=-1:print_format=json", "-f", "null", "-"])
        m = json.loads(err[err.rindex("{"): err.rindex("}") + 1])
        lufs, tp = float(m["input_i"]), float(m["input_tp"])
        check("Sonoridad", abs(lufs + 14) <= 1 and tp <= -0.5, f"{lufs:.1f} LUFS · TP {tp:.1f} dBTP")
        sil = ffmpeg_stderr(["-i", final, "-vn", "-af", "silencedetect=n=-50dB:d=2", "-f", "null", "-"])
        n_sil = len(re.findall(r"silence_start", sil))
        check("Silencios ≥2 s", n_sil == 0, f"{n_sil}")
    blk = ffmpeg_stderr(["-i", final, "-an", "-vf", "blackdetect=d=0.5:pix_th=0.10", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", blk)
    dips = sum(1 for r in timeline if r["transition_out"] == "dip_to_black")
    check("Negros (≥0,5 s)", len(blacks) <= dips + 2,
          f"{len(blacks)} tramos (transiciones a negro: {dips}, más inicio y final)")
    srt = project.path("subtitles", "es.srt")
    if srt.exists():
        cues = re.findall(r"(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})\n(.+?)(?:\n\n|\Z)",
                          srt.read_text(encoding="utf-8"), re.S)
        tosec = lambda s: int(s[:2]) * 3600 + int(s[3:5]) * 60 + float(s[6:].replace(",", "."))  # noqa: E731
        overlaps = sum(1 for i in range(len(cues) - 1) if tosec(cues[i][1]) > tosec(cues[i + 1][0]))
        long_lines = sum(1 for c in cues for line in c[2].split("\n") if len(line) > 42)
        late = cues and tosec(cues[-1][1]) > dur
        check("Subtítulos", overlaps == 0 and long_lines == 0 and not late,
              f"{len(cues)} cues · solapes {overlaps} · líneas >42: {long_lines} · fuera de duración: {bool(late)}")
    qc_dir = project.path("build", "qc")
    qc_dir.mkdir(parents=True, exist_ok=True)
    for old in qc_dir.glob("*.jpg"):
        old.unlink()
    step = 30 if dur > 120 else max(3, dur / 8)
    run_ffmpeg(["-i", final, "-vf", f"fps=1/{step:.2f},scale=960:-2", "-q:v", 3, qc_dir / "f_%03d.jpg"])
    frames = sorted(qc_dir.glob("*.jpg"))
    size_mb = final.stat().st_size / 1e6
    ok_all = all(c[1] for c in checks)
    lines = [f"# Control de calidad — {project.meta['title']}", "",
             f"Archivo: `export/final.mp4` · {size_mb:.0f} MB · **{'APTO' if ok_all else 'REVISAR'}**", "",
             "| Comprobación | Resultado | Detalle |", "|---|---|---|"]
    lines += [f"| {n} | {'✅' if ok else '❌'} | {d} |" for n, ok, d in checks]
    lines += ["", f"Fotogramas de muestra ({len(frames)}): `build/qc/` — revisar legibilidad y encuadre."]
    project.path("reports").mkdir(exist_ok=True)
    project.path("reports", "qc.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for n, ok, d in checks:
        print(f"  {'OK ' if ok else 'XX '} {n:16} {d}")
    return {"ok": ok_all, "checks": checks, "frames": [str(f) for f in frames]}


if __name__ == "__main__":
    run(Project(sys.argv[1]))
