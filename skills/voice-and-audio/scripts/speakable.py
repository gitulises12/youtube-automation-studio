"""Convierte narración escrita en texto pronunciable para TTS en español.

  python speakable.py "texto"                 → imprime la versión pronunciable
  python speakable.py --project <carpeta>     → genera build/narration_tts.json (no toca storyboard.json)

Convierte cifras, separadores de miles (23.000), decimales (3,5), horas (11:38),
porcentajes, unidades comunes y años. Avisa de los casos que necesitan revisión
humana (género de "un/una", siglas). Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
for _s in (sys.stdout, sys.stderr):  # consola de Windows (cp1252): forzar UTF-8 para tildes y símbolos
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

UNITS = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez",
         "once", "doce", "trece", "catorce", "quince", "dieciséis", "diecisiete", "dieciocho",
         "diecinueve", "veinte", "veintiuno", "veintidós", "veintitrés", "veinticuatro", "veinticinco",
         "veintiséis", "veintisiete", "veintiocho", "veintinueve"]
TENS = {30: "treinta", 40: "cuarenta", 50: "cincuenta", 60: "sesenta", 70: "setenta", 80: "ochenta",
        90: "noventa"}
HUNDREDS = {100: "ciento", 200: "doscientos", 300: "trescientos", 400: "cuatrocientos",
            500: "quinientos", 600: "seiscientos", 700: "setecientos", 800: "ochocientos",
            900: "novecientos"}
UNIT_WORDS = [
    (r"km/h", "kilómetros por hora"), (r"km²", "kilómetros cuadrados"), (r"km2", "kilómetros cuadrados"),
    (r"km", "kilómetros"), (r"m/s", "metros por segundo"), (r"m²", "metros cuadrados"), (r"kg", "kilos"),
    (r"t", "toneladas"), (r"m", "metros"), (r"cm", "centímetros"), (r"mm", "milímetros"),
    (r"°C", "grados"), (r"ºC", "grados"), (r"MW", "megavatios"), (r"kW", "kilovatios"),
    (r"US\$|USD", "dólares"), (r"€", "euros"),
]


#: Siglas: las que se deletrean se escriben como suenan; las que se leen como palabra se pasan a minúscula.
SIGLAS = {"EE. UU.": "Estados Unidos", "IA": "i a", "OCDE": "o ce de e", "UBS": "u be ese", "MIT": "eme i te",
          "UE": "u e", "GPS": "ge pe ese", "CEO": "ce e o", "USGS": "u ese ge ese", "OIT": "o i te", "UIT": "u i te",
          "FTC": "efe te ce", "NASA": "nasa", "INE": "ine", "PISA": "pisa", "UNESCO": "unesco", "UNICEF": "unicef",
          "ELIZA": "eliza"}


def below_1000(n: int) -> str:
    if n < 30:
        return UNITS[n]
    if n < 100:
        t, u = divmod(n, 10)
        return TENS[t * 10] + (f" y {UNITS[u]}" if u else "")
    if n == 100:
        return "cien"
    h, rest = divmod(n, 100)
    return HUNDREDS[h * 100] + (f" {below_1000(rest)}" if rest else "")


def number_to_words(n: int) -> str:
    if n < 0:
        return "menos " + number_to_words(-n)
    if n < 1000:
        return below_1000(n)
    if n < 1_000_000:
        th, rest = divmod(n, 1000)
        head = "mil" if th == 1 else f"{apocope(number_to_words(th))} mil"
        return head + (f" {below_1000(rest)}" if rest else "")
    if n < 1_000_000_000_000:
        mi, rest = divmod(n, 1_000_000)
        head = "un millón" if mi == 1 else f"{apocope(number_to_words(mi))} millones"
        return head + (f" {number_to_words(rest)}" if rest else "")
    return str(n)


def apocope(words: str) -> str:
    """'veintiuno mil' → 'veintiún mil'; 'uno' final → 'un' (ante sustantivo masculino)."""
    if words.endswith("veintiuno"):
        return words[:-9] + "veintiún"
    if words.endswith("uno"):
        return words[:-3] + "un"
    return words


MASC_IN_A = {"día", "días", "problema", "problemas", "mapa", "mapas", "sistema", "sistemas", "planeta",
             "planetas", "programa", "programas", "idioma", "idiomas", "tema", "temas", "clima", "climas",
             "esquema", "esquemas", "drama", "dramas", "poema", "poemas", "sofá", "pijama", "telegrama",
             "kilogramas", "gramas", "diagrama", "diagramas", "dilema", "dilemas", "metros", "kilómetros"}


#: Palabras terminadas en -a que NO son sustantivos (adverbios, preposiciones, verbos, determinantes).
NOT_NOUNS = {"ya", "para", "nada", "cada", "ahora", "hasta", "contra", "era", "eran", "fuera", "esa", "esas", "esta",
             "estas", "aquella", "aquellas", "una", "unas", "la", "las", "otra", "otras", "toda", "todas", "apenas",
             "mientras", "casi", "sola", "había", "habría", "tenía", "estaba", "llega", "llegaba", "usaba", "usa",
             "dejaba", "pasa", "pasaba", "encima", "afuera"}


def is_feminine(next_word: str) -> bool:
    w = next_word.lower().strip(",.;:¿?¡!")
    return bool(re.search(r"(a|as)$", w)) and w not in MASC_IN_A and w not in NOT_NOUNS


def feminize(words: str) -> str:
    """'doscientos uno' → 'doscientas una'. No toca lo que precede a 'millón/millones' (sustantivo masculino)."""
    m = list(re.finditer(r"\bmill(ón|ones)\b", words))
    head, tail = (words[:m[-1].end()], words[m[-1].end():]) if m else ("", words)
    tail = re.sub(r"ientos\b", "ientas", tail)
    tail = re.sub(r"\bveintiuno\b", "veintiuna", tail)
    tail = re.sub(r"\bveintiún\b", "veintiuna", tail)
    tail = re.sub(r"\buno\b", "una", tail)
    tail = re.sub(r"\bun mil\b", "una mil", tail)
    return head + tail


def decimal_to_words(int_part: str, dec_part: str) -> str:
    dec = dec_part if len(dec_part) <= 2 and not dec_part.startswith("0") else None
    head = number_to_words(int(int_part))
    if dec:
        return f"{head} coma {number_to_words(int(dec))}"
    return f"{head} coma " + " ".join(UNITS[int(d)] for d in dec_part)


def convert(text: str) -> tuple[str, list[str]]:
    warnings: list[str] = []

    def time_repl(m):
        h, mnt = int(m.group(1)), int(m.group(2))
        if h > 24 or mnt > 59:
            return m.group(0)
        hw = "una" if h in (1, 13) else number_to_words(h if h <= 12 else h)
        if mnt == 0:
            return f"{hw} en punto"
        if mnt == 30:
            return f"{hw} y media"
        return f"{hw} y {number_to_words(mnt)}"

    text = re.sub(r"\b(\d{1,2}):(\d{2})\b", time_repl, text)
    text = re.sub(r"(\d)\s?%", r"\1 por ciento", text)

    unit_alt = "|".join(u for u, _ in UNIT_WORDS)

    def unit_repl(m):
        unit = m.group(2)
        for pat, word in UNIT_WORDS:
            if re.fullmatch(pat, unit):
                return f"{m.group(1)} {word}"
        return m.group(0)

    text = re.sub(rf"(\d[\d.,]*)\s?({unit_alt})(?![\wáéíóú])", unit_repl, text)

    def num_repl(m):
        raw = m.group(0)
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", raw):
            value = int(raw.replace(".", ""))
            words = number_to_words(value)
        elif re.fullmatch(r"\d+,\d+", raw):
            a, b = raw.split(",")
            return decimal_to_words(a, b)
        elif re.fullmatch(r"\d+\.\d{1,2}", raw):
            warnings.append(f"'{raw}' parece decimal con punto; en español usa coma (se leyó como decimal)")
            a, b = raw.split(".")
            return decimal_to_words(a, b)
        elif raw.isdigit():
            value = int(raw)
            words = number_to_words(value)
        else:
            return raw
        nxt = text[m.end():m.end() + 20]
        if raw == "1" and re.match(r"\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|"
                                   r"setiembre|octubre|noviembre|diciembre)\b", nxt, re.I):
            return "primero"
        follow = re.match(r"\s+([a-záéíóúñ]+)", nxt, re.I)
        is_prep = follow and follow.group(1).lower() in {"de", "del", "a", "al", "y", "e", "o", "u", "en", "por",
                                                         "para", "con", "entre", "sobre", "sin", "hasta", "desde"}
        is_year = raw.isdigit() and len(raw) == 4 and 1000 <= int(raw) <= 2100  # los años no concuerdan en género
        if follow and not is_prep and not is_year:
            if is_feminine(follow.group(1)):
                words = feminize(words)
            elif words.endswith("uno"):
                words = apocope(words)
            if re.search(r"(uno|una|ún|ientos|ientas)\b", words):
                warnings.append(f"'{raw} {follow.group(1)}' → '{words}': confirma la concordancia de género")
        return words

    text = re.sub(r"\d+(?:[.,]\d+)*", num_repl, text)
    for sig, spoken in SIGLAS.items():  # siglas con pronunciación conocida
        text = re.sub(r"(?<![\w.])" + re.escape(sig) + r"(?![\w])", spoken, text)
    for sig in sorted(set(re.findall(r"\b[A-ZÁÉÍÓÚÑ]{2,}\b", text))):
        warnings.append(f"Sigla '{sig}': el TTS puede deletrearla o leerla como palabra; revisa")
    return text, warnings


def main() -> int:
    if len(sys.argv) >= 3 and sys.argv[1] == "--project":
        project = Path(sys.argv[2])
        board = json.loads((project / "storyboard.json").read_text(encoding="utf-8-sig"))
        out = []
        for s in board.get("segments", []):
            spoken, warns = convert(s.get("narration", ""))
            out.append({"id": s["id"], "tts_text": spoken, "warnings": warns})
            for w in warns:
                print(f"{s['id']}: {w}")
        dest = project / "build" / "narration_tts.json"
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(dest)
        return 0
    if len(sys.argv) >= 2:
        spoken, warns = convert(" ".join(sys.argv[1:]))
        print(spoken)
        for w in warns:
            print(f"  ! {w}", file=sys.stderr)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
