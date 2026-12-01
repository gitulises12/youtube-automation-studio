"""Valida un proyecto: project.json, storyboard.json y registers.json.

Uso:  python validate.py <carpeta-proyecto> [--json]
Salida: lista de ERRORES (bloquean) y AVISOS. Código de salida 1 si hay errores.
Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

WPS = 2.5  # palabras por segundo de narración (≈150 ppm)
PARTS = {"gancho", "contexto", "desarrollo", "giro", "climax", "consecuencias", "cierre", "pregunta"}
VISUAL_TYPES = {"archive_image", "archive_video", "map", "timeline", "diagram", "chart",
                "title_card", "generated_art", "ai_image", "cartoon", "kinetic_text", "question_card",
                "hyperframes"}  # hyperframes = escena HTML+GSAP renderizada con HyperFrames (formato short)
NEEDS_ASSET = {"archive_image", "archive_video"}
NEEDS_GENERATOR = {"map", "timeline", "chart", "diagram", "cartoon", "kinetic_text", "question_card"}
NEEDS_PROMPT = {"ai_image", "generated_art"}
TRANSITIONS = {"cut", "crossfade", "dip_to_black", "whip"}
ALLOWED_LICENSE = re.compile(
    r"^(PD|PD-USGov|PD-old|CC0|CC-BY-(2\.0|3\.0|4\.0)|CC-BY-SA-(2\.0|3\.0|4\.0)|"
    r"Pexels|Pixabay|YT-AudioLibrary|own|generated)$")
CLAIM_STATUS = {"verified", "partially", "unverified", "false"}


def load(path: Path, errors: list[str]):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError:
        errors.append(f"{path.name}: no está en UTF-8 (¿guardado con otra codificación?)")
    except json.JSONDecodeError as exc:
        errors.append(f"{path.name}: JSON inválido ({exc})")
    return None


def words(text: str) -> int:
    return len(re.findall(r"\w+", text or ""))


def validate(folder: Path) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    info: dict = {}

    project = load(folder / "project.json", errors)
    if project is None and not errors:
        errors.append("Falta project.json")
    board = load(folder / "storyboard.json", errors)
    regs = load(folder / "registers.json", errors) or {}

    sources = {s.get("id"): s for s in regs.get("sources", [])}
    claims = {c.get("id"): c for c in regs.get("claims", [])}
    assets = {a.get("id"): a for a in regs.get("assets", [])}

    # Registros
    for cid, c in claims.items():
        if c.get("status") not in CLAIM_STATUS:
            errors.append(f"Afirmación {cid}: estado inválido '{c.get('status')}'")
        for sid in c.get("source_ids", []):
            if sid not in sources:
                errors.append(f"Afirmación {cid}: fuente inexistente {sid}")
        srcs = [sources[s] for s in c.get("source_ids", []) if s in sources]
        if c.get("status") == "verified" and srcs and all(s.get("reliability") == "C" for s in srcs):
            errors.append(f"Afirmación {cid}: marcada 'verified' solo con fuentes de fiabilidad C")
    used_assets = {aid for s in (board or {}).get("segments", [])
                   for aid in (s.get("visual") or {}).get("asset_ids", []) + (s.get("audio") or {}).get("asset_ids", [])}
    for aid, a in assets.items():
        lic = a.get("license", "")
        if not ALLOWED_LICENSE.match(lic):
            if aid in used_assets:
                errors.append(f"Recurso {aid}: licencia no admitida '{lic}' y se usa en el storyboard")
            else:
                warnings.append(f"Recurso {aid}: bloqueado (licencia '{lic}'); no se usa")
            continue
        if lic.startswith("CC-BY") and not a.get("attribution"):
            errors.append(f"Recurso {aid}: {lic} exige texto de atribución")
        if lic.startswith("CC-BY-SA") and a.get("modified"):
            warnings.append(f"Recurso {aid}: CC BY-SA modificado; la adaptación debe compartirse igual")
        if a.get("path") and not (folder / a["path"]).exists():
            warnings.append(f"Recurso {aid}: archivo no encontrado ({a['path']})")
    info["requires_synthetic_disclosure"] = any(a.get("realistic_synthetic") for a in assets.values())

    # Storyboard
    if board:
        segs = board.get("segments", [])
        ids = [s.get("id") for s in segs]
        dupes = {i for i in ids if ids.count(i) > 1}
        if dupes:
            errors.append(f"IDs de segmento duplicados: {sorted(dupes)}")
        total_est = total_words = 0
        for s in segs:
            sid = s.get("id", "?")
            narr = s.get("narration", "")
            if not narr.strip():
                errors.append(f"{sid}: narración vacía")
            if s.get("part") not in PARTS:
                warnings.append(f"{sid}: 'part' desconocido '{s.get('part')}'")
            n = words(narr)
            total_words += n
            est = s.get("est_seconds")
            if not isinstance(est, (int, float)) or est <= 0:
                errors.append(f"{sid}: est_seconds ausente o inválido")
                est = n / WPS
            elif n and abs(est - n / WPS) > max(4, 0.35 * n / WPS):
                warnings.append(f"{sid}: est_seconds={est} pero la narración da ≈{n / WPS:.0f}s")
            total_est += est
            v = s.get("visual") or {}
            vt = v.get("type")
            if vt not in VISUAL_TYPES:
                errors.append(f"{sid}: visual.type inválido '{vt}'")
            if not v.get("description"):
                errors.append(f"{sid}: falta visual.description")
            if vt in NEEDS_ASSET and not v.get("asset_ids"):
                errors.append(f"{sid}: {vt} sin asset_ids")
            if vt in NEEDS_GENERATOR and not v.get("generator") and not v.get("asset_ids"):
                errors.append(f"{sid}: {vt} sin generator ni asset_ids")
            if vt in NEEDS_PROMPT and not v.get("prompt"):
                errors.append(f"{sid}: {vt} sin prompt")
            for aid in v.get("asset_ids", []):
                if aid not in assets:
                    errors.append(f"{sid}: recurso {aid} sin registro de licencia")
            if s.get("transition_out") not in TRANSITIONS:
                errors.append(f"{sid}: transition_out inválida '{s.get('transition_out')}'")
            for cid in s.get("claim_ids", []):
                c = claims.get(cid)
                if c is None:
                    errors.append(f"{sid}: afirmación {cid} inexistente")
                elif c.get("status") in ("unverified", "false"):
                    errors.append(f"{sid}: usa la afirmación {cid} con estado '{c['status']}'")
                elif c.get("status") == "partially":
                    warnings.append(f"{sid}: afirmación {cid} parcial; revisa que la redacción sea prudente")
            for cid in s.get("refutes_ids", []):  # mitos que el segmento desmiente
                c = claims.get(cid)
                if c is None:
                    errors.append(f"{sid}: refuta {cid}, que no existe")
                elif c.get("status") != "false":
                    errors.append(f"{sid}: refutes_ids incluye {cid}, pero su estado es '{c.get('status')}' (debe ser 'false')")
            for sid2 in s.get("source_ids", []):
                if sid2 not in sources:
                    errors.append(f"{sid}: fuente {sid2} inexistente")
            if re.search(r"\d", narr) and not s.get("claim_ids"):
                warnings.append(f"{sid}: contiene cifras pero ninguna claim_id")

        info.update(segments=len(segs), words=total_words, est_minutes=round(total_est / 60, 1))
        if segs:
            hook = segs[0].get("est_seconds") or 0
            if hook > 30:
                warnings.append(f"Gancho de {hook}s: conviene que dure menos de 30 s")
        if project and segs and project.get("mode") == "dinamico":
            if segs[-1].get("visual", {}).get("type") != "question_card" and segs[-1].get("part") != "pregunta":
                warnings.append("Modalidad dinámica: el vídeo debería terminar con una pregunta para los comentarios")
            long_segs = [s.get("id") for s in segs if (s.get("est_seconds") or 0) > 9]
            if long_segs:
                warnings.append(f"Modalidad dinámica: segmentos de más de 9 s (ritmo lento): {', '.join(long_segs[:8])}")
        if project and segs:
            lo, hi = project.get("target_minutes", [0, 999])
            m = total_est / 60
            if m > hi:
                warnings.append(f"Duración estimada {m:.1f} min > máximo {hi}: recorta, no comprimas")
            elif m < lo:
                warnings.append(f"Duración estimada {m:.1f} min < mínimo {lo}: aceptable si el tema está agotado; no rellenes")

    # Coherencia de estado
    if project:
        stage = project.get("stage", 0)
        appr = project.get("approvals", {})
        if stage >= 6 and not (appr.get("script") or {}).get("decision") == "approved":
            errors.append("Etapa ≥6 sin aprobación humana del guion")
        if stage >= 16 and not (appr.get("delivery") or {}).get("decision") == "approved":
            errors.append("Etapa 16 sin aprobación humana de la entrega")
        if (project.get("youtube") or {}).get("privacy") not in (None, "private"):
            warnings.append("youtube.privacy distinto de 'private': la publicación la hace el usuario")
        info["stage"] = stage

    return {"errors": errors, "warnings": warnings, "info": info}


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    result = validate(Path(sys.argv[1]))
    if "--json" in sys.argv:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for k, v in result["info"].items():
            print(f"  {k}: {v}")
        for e in result["errors"]:
            print(f"ERROR  {e}")
        for w in result["warnings"]:
            print(f"AVISO  {w}")
        print(f"\n{len(result['errors'])} errores · {len(result['warnings'])} avisos")
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
