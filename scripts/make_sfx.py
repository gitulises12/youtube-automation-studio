"""Genera la biblioteca de efectos de sonido y la música alegre propias (licencia 'own') con FFmpeg.

Uso:  .venv/Scripts/python scripts/make_sfx.py
Salida: library/sfx/*.wav + library/sfx/catalog.json · library/music/own_playful_01.wav (+ catálogo de música)
Todo es síntesis (senos, ruido, envolventes): sin material de terceros.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.common import LIBRARY, run_ffmpeg  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

SFX = {
    # tag: (filtro lavfi de entrada, cadena de filtros, descripción)
    "pop": ("sine=f=880:d=0.12", "afade=t=out:st=0.02:d=0.1,asetrate=48000*1.0,volume=0.8", "Pop corto (aparición)"),
    "whoosh": ("anoisesrc=c=pink:d=0.45:a=0.6", "highpass=f=400,lowpass=f=4000,afade=t=in:d=0.2,afade=t=out:st=0.2:d=0.25,"
               "aphaser=in_gain=0.6:speed=2", "Barrido de aire (transición)"),
    "ding": ("sine=f=1318:d=0.8", "afade=t=out:st=0.05:d=0.75,aecho=0.8:0.5:120:0.3,volume=0.6", "Campanita (dato curioso)"),
    "tick": ("sine=f=2000:d=0.03", "afade=t=out:d=0.03,apad=pad_dur=0.47,aloop=loop=5:size=24000,volume=0.5",
             "Tic-tac de reloj (3 s)"),
    "thud": ("sine=f=70:d=0.4", "afade=t=out:st=0.02:d=0.38,volume=1.0", "Golpe grave (impacto)"),
    "boing": ("sine=f=220:d=0.5", "vibrato=f=12:d=0.9,afade=t=out:st=0.1:d=0.4,volume=0.6", "Muelle suave (humor)"),
    "rumble": ("anoisesrc=c=brown:d=2.5:a=0.9", "lowpass=f=180,afade=t=in:d=0.6,afade=t=out:st=1.5:d=1,volume=1.2",
               "Retumbar (rotura)"),
}


def main() -> int:
    sfx_dir = LIBRARY / "sfx"
    sfx_dir.mkdir(parents=True, exist_ok=True)
    cat = []
    for tag, (src, chain, desc) in SFX.items():
        out = sfx_dir / f"own_{tag}.wav"
        run_ffmpeg(["-f", "lavfi", "-i", src, "-af", chain, "-ar", 48000, "-ac", 1, out])
        cat.append({"file": out.name, "tag": tag, "license": "own", "author": "YouTube Automation Studio",
                    "attribution": "", "license_url": "", "notes": desc + " · sintetizado con FFmpeg"})
        print(f"  sfx {tag:7} → {out.name}")
    (sfx_dir / "catalog.json").write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")

    # Ambientes de la modalidad documental (mismas recetas que la versión inicial del estudio)
    ambient = {
        "own_tension_low_01.wav": ("tension_low", "Drone grave (senos + ruido marrón)", [
            "-f", "lavfi", "-i", "sine=f=55:d=40", "-f", "lavfi", "-i", "sine=f=82.4:d=40", "-f", "lavfi", "-i",
            "anoisesrc=c=brown:a=0.4:d=40", "-filter_complex",
            "[0]volume=0.5,tremolo=f=0.15:d=0.4[a];[1]volume=0.25,tremolo=f=0.1:d=0.6[b];[2]lowpass=f=300,volume=0.35[c];"
            "[a][b][c]amix=inputs=3:normalize=0,afade=t=in:d=3,afade=t=out:st=36:d=4,aecho=0.8:0.7:900:0.3"]),
        "own_investigation_01.wav": ("investigation", "Pulso grave (senos + ruido rosa)", [
            "-f", "lavfi", "-i", "sine=f=110:d=60", "-f", "lavfi", "-i", "sine=f=164.8:d=60", "-f", "lavfi", "-i",
            "sine=f=220:d=60", "-f", "lavfi", "-i", "anoisesrc=c=pink:a=0.15:d=60", "-filter_complex",
            "[0]volume=0.35,tremolo=f=0.9:d=0.5[a];[1]volume=0.18,tremolo=f=0.45:d=0.7[b];[2]volume=0.08,tremolo=f=1.8:d=0.9[c];"
            "[3]lowpass=f=900,highpass=f=200,volume=0.25[n];[a][b][c][n]amix=inputs=4:normalize=0,afade=t=in:d=3,"
            "afade=t=out:st=55:d=5,aecho=0.8:0.6:700:0.35"]),
        "own_aftermath_01.wav": ("aftermath", "Acorde lento y cálido", [
            "-f", "lavfi", "-i", "sine=f=98:d=60", "-f", "lavfi", "-i", "sine=f=146.8:d=60", "-f", "lavfi", "-i",
            "sine=f=220:d=60", "-f", "lavfi", "-i", "sine=f=293.7:d=60", "-filter_complex",
            "[0]volume=0.3,tremolo=f=0.1:d=0.3[a];[1]volume=0.2,tremolo=f=0.13:d=0.4[b];[2]volume=0.12,tremolo=f=0.17:d=0.5[c];"
            "[3]volume=0.06,tremolo=f=0.11:d=0.6[e];[a][b][c][e]amix=inputs=4:normalize=0,lowpass=f=1800,afade=t=in:d=4,"
            "afade=t=out:st=54:d=6,aecho=0.8:0.75:1200:0.4"]),
    }
    mcat_path = LIBRARY / "music" / "catalog.json"
    (LIBRARY / "music").mkdir(parents=True, exist_ok=True)
    mcat = json.loads(mcat_path.read_text(encoding="utf-8")) if mcat_path.exists() else []
    for fname, (tag, desc, args) in ambient.items():
        run_ffmpeg([*args, "-ar", 48000, "-ac", 1, LIBRARY / "music" / fname])
        if not any(c["file"] == fname for c in mcat):
            mcat.append({"file": fname, "tag": tag, "license": "own", "author": "YouTube Automation Studio",
                         "attribution": "", "license_url": "", "notes": desc + " · sintetizado con FFmpeg"})
        print(f"  música {tag:13} → {fname}")
    mcat_path.write_text(json.dumps(mcat, ensure_ascii=False, indent=2), encoding="utf-8")

    # Música alegre: bajo saltarín + acordes con pulso (Do mayor, 112 ppm aprox.)
    music = LIBRARY / "music" / "own_playful_01.wav"
    run_ffmpeg(["-f", "lavfi", "-i", "sine=f=130.8:d=60", "-f", "lavfi", "-i", "sine=f=196:d=60",
                "-f", "lavfi", "-i", "sine=f=261.6:d=60", "-f", "lavfi", "-i", "sine=f=329.6:d=60",
                "-filter_complex",
                "[0]volume=0.35,tremolo=f=3.73:d=0.9[a];[1]volume=0.18,tremolo=f=1.87:d=0.8[b];"
                "[2]volume=0.12,tremolo=f=7.47:d=0.95[c];[3]volume=0.08,tremolo=f=3.73:d=0.95[e];"
                "[a][b][c][e]amix=inputs=4:normalize=0,lowpass=f=2500,afade=t=in:d=1,afade=t=out:st=57:d=3,"
                "aecho=0.8:0.4:268:0.2", "-ar", 48000, "-ac", 1, music])
    mcat_path = LIBRARY / "music" / "catalog.json"
    mcat = json.loads(mcat_path.read_text(encoding="utf-8")) if mcat_path.exists() else []
    if not any(c["file"] == music.name for c in mcat):
        mcat.append({"file": music.name, "tag": "playful", "license": "own", "author": "YouTube Automation Studio",
                     "attribution": "", "license_url": "",
                     "notes": "Pulso alegre sintetizado con FFmpeg (modalidad dinámica). Provisional."})
        mcat_path.write_text(json.dumps(mcat, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  música playful → {music.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
