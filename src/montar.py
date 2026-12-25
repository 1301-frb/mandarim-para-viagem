"""Junta as listas, pagina.html e audio/*.mp3 em um único index.html que funciona sem internet."""
import base64
import json
import re
import unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sons = {}

INICIAL = "zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw]"
FINAL = "iang|iong|uang|ang|eng|ing|ong|ian|iao|uai|uan|ai|ei|ao|ou|an|en|in|un|ia|ie|iu|ua|uo|ui|ue|er|a|o|e|i|u"


def silabas(palavra, n):
    """Separa o pinyin de uma palavra em n sílabas: ('shǒujī', 2) -> ['shǒu', 'jī']."""
    letras = [c for c in unicodedata.normalize("NFD", palavra) if not unicodedata.combining(c)]
    padrao = f"((?:{INICIAL})?(?:{FINAL}))" + f"((?:{INICIAL})(?:{FINAL}))" * (n - 1)
    m = re.fullmatch(padrao, "".join(letras).lower())
    if not m:
        raise SystemExit(f"não consegui separar {palavra} em {n}")
    return [palavra[a:b] for a, b in (m.span(k + 1) for k in range(n))]


def le_significados():
    geral, so_na_frase, feita_de = {}, {}, {}
    for linha in (AQUI / "vocabulario.txt").read_text("utf8").splitlines():
        if " + " in linha and linha[0] not in "#@":
            zh, *_, nota = linha.split("|")
            feita_de[zh] = nota.partition(". ")[0]
    for linha in (AQUI / "significados.txt").read_text("utf8").splitlines():
        if "=" in linha:
            zh, pecas = linha.split("=")
            feita_de[zh] = pecas
        elif linha and linha[0] != "#":
            chave, sig = linha.split("|")
            if ">" in chave:
                so_na_frase[tuple(chave.split(">"))] = sig
            else:
                geral[chave] = sig
    return geral, so_na_frase, feita_de


def pecas_de(zh, py, texto):
    """'飞 voar + 机 máquina' -> [('飞', 'fēi', 'voar'), ('机', 'jī', 'máquina')]."""
    sils, saida = silabas(py.replace(" ", ""), len(zh)), []
    for p in texto.split(" + "):
        c, sig = p.split(" ", 1)
        saida.append((c, "".join(sils[:len(c)]), sig))
        sils = sils[len(c):]
    if "".join(c for c, *_ in saida) != zh:
        raise SystemExit(f"a divisão não bate com {zh}: {texto}")
    return saida


def separa(zh, py):
    """Junta cada palavra do pinyin aos seus caracteres: [('刷卡', 'shuākǎ'), ...]."""
    letras, saida = re.sub(r"\W", "", zh), []
    palavras = re.findall(r"[^\s,.?!…]+", py)
    # Cada caractere é uma sílaba; acha quantas cada palavra tem.
    for w in palavras:
        for n in range(1, len(letras) + 1):
            try:
                silabas(w, n)
                break
            except SystemExit:
                continue
        saida.append((letras[:n], w))
        letras = letras[n:]
    if letras:
        raise SystemExit(f"pinyin e caracteres não batem: {zh} {py}")
    return saida


NOMES = {"中文", "英语", "英文", "中国", "北京", "巴西人", "支付宝", "微信"}  # pinyin com maiúscula
GERAL, SO_NA_FRASE, FEITA_DE = le_significados()


def le(arquivo, prefixo):
    temas, n = [], 0
    for linha in (AQUI / arquivo).read_text("utf8").splitlines():
        if not linha or linha[0] == "#":
            continue
        if linha[0] == "@":
            i, pt, en = linha[1:].split("|")
            temas.append({"id": i, "pt": pt, "en": en, "frases": []})
            continue
        n += 1
        zh, py, pt, en, nota = linha.lstrip("*").split("|")
        f = {"id": f"{prefixo}{n:03d}", "zh": zh, "py": py, "pt": pt, "en": en, "nota": nota}
        if linha[0] == "*":
            f["ess"] = 1
        if " + " in nota:  # "飞 voar + 机 máquina. Resto da nota"
            pecas, _, f["nota"] = nota.partition(". ")
            f["forma"] = pecas_de(zh, py, pecas)
        elif not prefixo:
            partes = separa(zh, py)
            f["forma"] = []
            for c, w in partes:
                w = w if c in NOMES else w.lower()
                dentro = pecas_de(c, w, FEITA_DE[c]) if c in FEITA_DE else []
                if len(partes) > 1:
                    f["forma"].append((c, w, SO_NA_FRASE.get((zh, c)) or GERAL[c], dentro))
                else:  # frase de uma palavra só: mostra direto as peças
                    f["forma"] = dentro
        temas[-1]["frases"].append(f)
        for m in "nl":
            k = f"{f['id']}-{m}"
            sons[k] = base64.b64encode((AQUI.parent / f"audio/{k}.mp3").read_bytes()).decode()
    print(arquivo, n)
    return temas


def seguro(x):
    return json.dumps(x, ensure_ascii=False).replace("</", "<\\/")


dados = {"frases": le("frases.txt", ""), "vocab": le("vocabulario.txt", "v")}
html = (AQUI / "pagina.html").read_text("utf8")
html = html.replace("__ESS__", str(sum("ess" in f for t in dados["frases"] for f in t["frases"])))
html = html.replace("__DADOS__", seguro(dados)).replace("__SONS__", seguro(sons))
(AQUI.parent / "index.html").write_text(html, "utf8")
print(len(sons), "áudios,", round(len(html) / 1e6, 1), "MB")
