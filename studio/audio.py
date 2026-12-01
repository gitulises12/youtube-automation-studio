"""Etapa 9: pista de voz con pausas exactas + música por bloques con ducking + mezcla a −14 LUFS.

Música: library/music/catalog.json → [{"file", "tag", "license", "author", "attribution", "license_url"}].
Cada pista usada se registra en registers.json y se anota en el storyboard (audio.asset_ids),
para que youtube-compliance la acredite.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

from .common import LIBRARY, Project, build_timeline, ffmpeg_stderr, run_ffmpeg

SR = 48000
MUSIC_GAIN_DB = -6.0   # nivel de la cama antes del ducking (sobre música normalizada a −20 LUFS)


def voice_track(project: Project, timeline: list[dict]) -> Path:
    total = int(round(sum(r["duration"] for r in timeline) * SR))
    track = np.zeros(total, dtype=np.float32)
    for r in timeline:
        data, sr = sf.read(project.path("audio", "voice", f"{r['id']}.wav"), dtype="float32", always_2d=False)
        if data.ndim > 1:
            data = data.mean(axis=1)
        if sr != SR:
            raise ValueError(f"{r['id']}.wav a {sr} Hz; se esperaba {SR} (regenera la voz)")
        start = int(round(r["start"] * SR))
        end = min(total, start + len(data))
        track[start:end] += data[: end - start]
    out = project.path("build", "voice_track.wav")
    sf.write(out, track, SR, subtype="PCM_24")
    return out


def catalog() -> list[dict]:
    path = LIBRARY / "music" / "catalog.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def music_blocks(project: Project, timeline: list[dict]) -> list[dict]:
    """Agrupa segmentos consecutivos con la misma etiqueta de música."""
    segs = {s["id"]: s for s in project.segments}
    blocks = []
    for r in timeline:
        a = segs[r["id"]].get("audio") or {}
        tag = a.get("music") if a.get("music_level", "duck") != "none" else None
        if blocks and blocks[-1]["tag"] == tag:
            blocks[-1]["end"] = r["start"] + r["duration"]
            blocks[-1]["ids"].append(r["id"])
        else:
            blocks.append({"tag": tag, "start": r["start"], "end": r["start"] + r["duration"], "ids": [r["id"]]})
    return blocks


def register_music(project: Project, entry: dict, seg_ids: list[str], folder: str = "music") -> str:
    regs = project.read("registers.json")
    origin = f"library/{folder}/{entry['file']}"
    found = next((a for a in regs["assets"] if a.get("origin_url") == origin), None)
    if not found:
        nums = [int(a["id"][1:]) for a in regs["assets"] if re.fullmatch(r"A\d+", a.get("id", ""))]
        found = {"id": f"A{1 + max(nums or [0]):03d}", "path": f"../../{origin}", "origin_url": origin,
                 "author": entry.get("author", ""), "license": entry["license"],
                 "license_url": entry.get("license_url", ""), "attribution": entry.get("attribution", ""),
                 "modified": True, "ai_generated": False, "realistic_synthetic": False,
                 "notes": f"{'Música' if folder == 'music' else 'Efecto de sonido'} ({entry['tag']})"}
        regs["assets"].append(found)
        project.write("registers.json", regs)
    board = project.board
    for s in board["segments"]:
        if s["id"] in seg_ids:
            ids = s.setdefault("audio", {}).setdefault("asset_ids", [])
            if found["id"] not in ids:
                ids.append(found["id"])
    project.write("storyboard.json", board)
    # registro propio del audio: sobrevive aunque se reconstruya el storyboard (lo lee license_audit.py)
    reg_path = project.path("build", "audio_assets.json")
    reg = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {}
    reg[found["id"]] = sorted(set(reg.get(found["id"], [])) | set(seg_ids))
    project.write("build/audio_assets.json", reg)
    return found["id"]


def music_track(project: Project, timeline: list[dict]) -> Path | None:
    cat = catalog()
    total = sum(r["duration"] for r in timeline)
    blocks = [b for b in music_blocks(project, timeline) if b["tag"]]
    if not blocks:
        return None
    used = {}
    track = np.zeros(int(round(total * SR)), dtype=np.float32)
    for b in blocks:
        options = [c for c in cat if c["tag"] == b["tag"] and (LIBRARY / "music" / c["file"]).exists()]
        real = [c for c in options if c.get("real")]
        options = real or options  # grabaciones reales primero; la síntesis propia solo como respaldo
        if not options:
            print(f"  aviso: no hay música con etiqueta '{b['tag']}' en library/music/catalog.json "
                  f"(segmentos {b['ids'][0]}–{b['ids'][-1]} sin música)")
            continue
        entry = options[used.get(b["tag"], 0) % len(options)]
        used[b["tag"]] = used.get(b["tag"], 0) + 1
        dur = b["end"] - b["start"]
        tmp = project.path("build", f"music_{b['ids'][0]}.wav")
        fade_out = min(2.0, dur / 3)
        run_ffmpeg(["-stream_loop", "-1", "-i", LIBRARY / "music" / entry["file"], "-t", f"{dur:.3f}",
                    "-af", f"loudnorm=I=-20:TP=-2,afade=t=in:d=1.2,afade=t=out:st={dur - fade_out:.3f}:d={fade_out:.3f}",
                    "-ar", SR, "-ac", 1, tmp])
        data, _ = sf.read(tmp, dtype="float32")
        s = int(round(b["start"] * SR))
        track[s:s + len(data)] += data[: len(track) - s]
        register_music(project, entry, b["ids"])
    out = project.path("build", "music_track.wav")
    sf.write(out, track, SR, subtype="PCM_24")
    return out


def measure(path: Path) -> dict:
    err = ffmpeg_stderr(["-i", path, "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=json", "-f", "null", "-"])
    return json.loads(err[err.rindex("{"): err.rindex("}") + 1])


SFX_GAIN_DB = -9.0


def sfx_track(project: Project, timeline: list[dict]) -> Path | None:
    """Efectos por segmento: audio.sfx = ["pop", {"tag": "whoosh", "at": 0.0, "gain": -3}, ...].
    'at' = segundos desde el inicio del segmento (por defecto 0.15). Sin ducking: son puntuales."""
    cat_path = LIBRARY / "sfx" / "catalog.json"
    by_tag: dict[str, list[dict]] = {}
    for c in (json.loads(cat_path.read_text(encoding="utf-8")) if cat_path.exists() else []):
        if (LIBRARY / "sfx" / c["file"]).exists():  # en un clon nuevo las grabaciones aún no están descargadas
            by_tag.setdefault(c["tag"], []).append(c)
    for tag, items in by_tag.items():  # reales primero; síntesis solo si no hay grabación
        real = [c for c in items if c.get("real")]
        by_tag[tag] = real or items
    cat = {tag: items[0] for tag, items in by_tag.items()}  # (compatibilidad: usado al registrar)
    segs = {s["id"]: s for s in project.segments}
    total = int(round(sum(r["duration"] for r in timeline) * SR))
    track = np.zeros(total, dtype=np.float32)
    used: dict[str, list[str]] = {}
    for r in timeline:
        for item in (segs[r["id"]].get("audio") or {}).get("sfx", []) or []:
            item = {"tag": item} if isinstance(item, str) else item
            options = by_tag.get(item["tag"]) or []
            # varía entre grabaciones de la misma etiqueta según el segmento (no siempre el mismo whoosh)
            entry = options[sum(map(ord, r["id"] + item["tag"])) % len(options)] if options else None
            if item.get("file"):  # grabación concreta elegida (p. ej. tras escucharla con Earshot)
                entry = next((c for c in options if c["file"].endswith(item["file"])), entry)
            if not entry:
                print(f"  aviso: efecto '{item['tag']}' no está en library/sfx/catalog.json ({r['id']})")
                continue
            data, sr = sf.read(LIBRARY / "sfx" / entry["file"], dtype="float32", always_2d=False)
            if data.ndim > 1:
                data = data.mean(axis=1)
            if item.get("dur"):  # ambientes largos (viento, soldadura): recorte con fundidos
                n = min(len(data), int(float(item["dur"]) * sr))
                data = data[:n].copy()
                f_in, f_out = min(n // 4, int(float(item.get("fade_in", 0.05)) * sr)), min(n // 2, int(0.25 * sr))
                if f_in:
                    data[:f_in] *= np.linspace(0, 1, f_in, dtype=np.float32)
                data[n - f_out:] *= np.linspace(1, 0, f_out, dtype=np.float32)
            gain = 10 ** ((SFX_GAIN_DB + float(item.get("gain", 0))) / 20)
            s = int(round((r["start"] + float(item.get("at", 0.15))) * SR))
            # golpes y barridos cortos: el PICO cae en 'at' (una grabación real puede tardar 0,3 s en llegar al golpe);
            # los efectos largos (retumbos, ambientes) empiezan en 'at'. Earshot lo comprueba ("sfx … OK").
            lead = int(np.abs(data).argmax())
            if item.get("align", "peak" if len(data) <= 2.5 * SR else "start") == "peak" and lead > int(0.03 * SR):
                cut = max(0, lead - s - int(0.01 * SR)) if s < lead else 0
                s, data = max(0, s - lead + int(0.01 * SR)), data[cut:]
            e = min(total, s + len(data))
            if s < total:
                track[s:e] += data[: e - s] * gain
                used.setdefault(entry["file"], (entry, []))[1].append(r["id"])
    if not used:
        return None
    for _file, (entry, ids) in used.items():  # se acredita exactamente el archivo que sonó
        register_music(project, entry, ids, folder="sfx")
    out = project.path("build", "sfx_track.wav")
    sf.write(out, track, SR, subtype="PCM_24")
    return out


def run(project: Project) -> dict:
    project.path("build", "audio_assets.json").unlink(missing_ok=True)  # cada mezcla registra lo que usa ahora
    board = project.board  # y las referencias de audio del storyboard se recalculan
    for s in board.get("segments", []):
        (s.get("audio") or {}).pop("asset_ids", None)
    project.write("storyboard.json", board)
    timeline = build_timeline(project)
    voice = voice_track(project, timeline)
    music = music_track(project, timeline)
    sfx = sfx_track(project, timeline)
    premix = project.path("build", "premix.wav")
    if music:
        run_ffmpeg(["-i", voice, "-i", music, "-filter_complex",
                    f"[1:a]volume={project.meta.get('music_gain_db', MUSIC_GAIN_DB)}dB[m];[0:a]asplit[v1][v2];"
                    "[m][v2]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=450:makeup=1[duck];"
                    "[v1][duck]amix=inputs=2:normalize=0:duration=first", "-ar", SR, premix])
    else:
        run_ffmpeg(["-i", voice, "-ar", SR, premix])
    if sfx:
        with_sfx = project.path("build", "premix_sfx.wav")
        run_ffmpeg(["-i", premix, "-i", sfx, "-filter_complex", "[0:a][1:a]amix=inputs=2:normalize=0:duration=first",
                    "-ar", SR, with_sfx])
        premix = with_sfx
    m = measure(premix)
    out = project.path("audio", "mix.wav")
    run_ffmpeg(["-i", premix, "-af",
                f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
                f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:"
                "linear=true", "-ar", SR, "-ac", 2, out])
    final = measure(out)
    result = {"lufs": float(final["input_i"]), "true_peak": float(final["input_tp"]),
              "duration": round(sum(r["duration"] for r in timeline), 2), "music": bool(music)}
    print(f"  mezcla: {result['lufs']:.1f} LUFS · TP {result['true_peak']:.1f} dBTP · {result['duration']}s · "
          f"música: {'sí' if music else 'no'}")
    project.log(9, f"Mezcla: {result['lufs']:.1f} LUFS, TP {result['true_peak']:.1f}", "done")
    return result


if __name__ == "__main__":
    run(Project(sys.argv[1]))
