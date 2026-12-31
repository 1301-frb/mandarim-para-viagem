"""Escreve o pinyin do jeito que um brasileiro leria: 'Nǐ hǎo' -> 'ni rrau'.

É uma aproximação e não mostra o tom, que continua no acento do pinyin.
"""
import re
import unicodedata

INICIAL = "zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw]"
FINAL = "iang|iong|uang|ang|eng|ing|ong|ian|iao|uai|uan|ai|ei|ao|ou|an|en|in|un|ia|ie|iu|ua|uo|ui|ue|er|a|o|e|i|u"

SOM_INICIAL = {"q": "tch", "x": "ch", "j": "dj", "zh": "dj", "ch": "tch", "sh": "sh", "r": "j",
               "z": "dz", "c": "ts", "h": "rr"}
SOM_FINAL = {"ao": "au", "e": "â", "en": "ân", "eng": "âng", "er": "âr", "ian": "ién", "iao": "iau", "ie": "ié",
             "iong": "iung", "iu": "iôu", "o": "uô", "ong": "ung", "ou": "ôu", "ui": "uei", "un": "uen", "uo": "uô"}
# Sílabas que começam com y ou w já são a própria final.
INTEIRAS = {"yi": "i", "ya": "ia", "yan": "ién", "yang": "iang", "yao": "iau", "ye": "ié", "you": "iôu",
            "yong": "iung", "yin": "in", "ying": "ing", "yu": "ü", "yuan": "üén", "yue": "üé", "yun": "ün",
            "wu": "u", "wa": "ua", "wo": "uô", "wai": "uai", "wei": "uei", "wan": "uan", "wen": "uen", "wang": "uang",
            "gei": "guei", "gui": "gwei", "kui": "kwei"}


def silabas(palavra, n):
    """Separa o pinyin de uma palavra em n sílabas: ('shǒujī', 2) -> ['shǒu', 'jī']."""
    letras = [c for c in unicodedata.normalize("NFD", palavra) if not unicodedata.combining(c)]
    padrao = f"((?:{INICIAL})?(?:{FINAL}))" + f"((?:{INICIAL})(?:{FINAL}))" * (n - 1)
    m = re.fullmatch(padrao, "".join(letras).lower())
    if not m:
        raise ValueError(f"não consegui separar {palavra} em {n}")
    return [palavra[a:b] for a, b in (m.span(k + 1) for k in range(n))]


def le_silaba(silaba):
    s = "".join(c for c in unicodedata.normalize("NFD", silaba.lower()) if c == "\u0308" or not unicodedata.combining(c))
    trema = "\u0308" in s
    s = s.replace("\u0308", "")
    if s in INTEIRAS:
        return INTEIRAS[s]
    ini, fim = re.fullmatch(f"({INICIAL})?({FINAL})", s).groups()
    ini = ini or ""
    if fim == "i" and ini in ("zh", "ch", "sh", "r"):
        som = "âr"
    elif fim == "i" and ini in ("z", "c", "s"):
        som = "â"
    elif trema or (ini in ("j", "q", "x") and fim[0] == "u"):
        som = {"u": "ü", "uan": "üén", "ue": "üé", "un": "ün"}[fim]
    else:
        som = SOM_FINAL.get(fim, fim)
    ini = SOM_INICIAL.get(ini, ini)
    if ini in ("d", "t") and som[0] == "i":  # senão o brasileiro lê "dji" e "tchi"
        ini += "’"
    return ini + som


def todas_as_silabas(palavra):
    if "'" in palavra:  # shí'èr: o apóstrofo separa as sílabas
        return [s for p in palavra.split("'") for s in todas_as_silabas(p)]
    for n in range(1, 7):
        try:
            return silabas(palavra, n)
        except ValueError:
            continue
    raise SystemExit(f"pinyin que não sei ler: {palavra}")


def pronuncia(py):
    return re.sub(r"[^\s,.?!…]+", lambda m: "-".join(le_silaba(s) for s in todas_as_silabas(m[0])), py)
