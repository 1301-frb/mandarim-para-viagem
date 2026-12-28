"""Junta as listas, pagina.html, audio/*.mp3 e fotos/ em um único index.html que funciona sem internet."""
import base64
import hashlib
import json
import re
import unicodedata
from pathlib import Path

from pronuncia import pronuncia, silabas

AQUI = Path(__file__).resolve().parent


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
            except ValueError:
                continue
        saida.append((letras[:n], w))
        letras = letras[n:]
    if letras:
        raise SystemExit(f"pinyin e caracteres não batem: {zh} {py}")
    return saida


NOMES = {"中文", "英语", "英文", "中国", "北京", "巴西人", "支付宝", "微信", "小美"}  # pinyin com maiúscula
GERAL, SO_NA_FRASE, FEITA_DE = le_significados()


def cards_de(zh, py):
    """As palavras da frase, cada uma com significado e peças."""
    partes, saida = separa(zh, py), []
    for c, w in partes:
        w = w if c in NOMES else w.lower()
        dentro = pecas_de(c, w, FEITA_DE[c]) if c in FEITA_DE else []
        if len(partes) == 1:  # frase de uma palavra só: mostra direto as peças
            return dentro
        saida.append((c, w, SO_NA_FRASE.get((zh, c)) or GERAL[c], dentro))
    return saida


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
        f = {"id": f"{prefixo}{n:03d}", "zh": zh, "py": py, "som": pronuncia(py), "pt": pt, "en": en, "nota": nota}
        if linha[0] == "*":
            f["ess"] = 1
        if " + " in nota:  # "飞 voar + 机 máquina. Resto da nota"
            pecas, _, f["nota"] = nota.partition(". ")
            f["forma"] = pecas_de(zh, py, pecas)
        elif not prefixo:
            f["forma"] = cards_de(zh, py)
        temas[-1]["frases"].append(f)
    return temas


TOM = {"\u0304": 1, "\u0301": 2, "\u030c": 3, "\u0300": 4}


def nome_do_som(py):
    """'shǒujī' -> 'p-sho3uji1': um nome de arquivo sem acentos para cada pronúncia."""
    saida = ""
    for c in unicodedata.normalize("NFD", py.lower()):
        saida += str(TOM[c]) if c in TOM else "v" if c == "\u0308" else c
    return "p-" + saida.replace("uv", "v")


def le_situacoes(ja_existe):
    """Devolve as conversas e as falas novas; 'ja_existe' vai de mandarim para o id da frase do guia."""
    cenas, falas, passo = [], {}, None

    def fala(campos, voz):
        """O id vem do texto, então mudar a ordem das conversas não troca os áudios."""
        zh, py, pt, en = campos
        i = f"{voz}-{hashlib.sha1((zh + py).encode()).hexdigest()[:8]}"
        falas.setdefault(i, {"id": i, "zh": zh, "py": py, "som": pronuncia(py), "pt": pt, "en": en, "nota": "",
                             "forma": cards_de(zh, py)})
        return i

    for linha in (AQUI / "situacoes.txt").read_text("utf8").splitlines():
        if linha[:2] == "# " or not linha:
            continue
        if linha[0] == "@":
            i, pt, en, texto = linha[1:].split("|")
            cenas.append({"id": i, "pt": pt, "en": en, "texto": texto, "passos": {}})
        elif linha[0] == "#":
            passo = cenas[-1]["passos"][linha[1:]] = {"fala": None, "respostas": []}
        else:
            campos = linha[2:].split("|")
            if linha[0] == ">":
                passo["fala"] = fala(campos, "a")
                continue
            *campos, destino = campos
            if len(campos) > 1:
                ja_existe[campos[0]] = fala(campos, "s")
            passo["respostas"].append([ja_existe[campos[0]], destino, int(linha[0] == "-")])
    for c in cenas:
        alvos = {d for p in c["passos"].values() for _, d, serve in p["respostas"] if serve}
        if alvos | {"1"} != set(c["passos"]):
            raise SystemExit(f"passos soltos em {c['id']}: {alvos ^ set(c['passos'])}")
    return cenas, list(falas.values())


def le_mapas(palavras):
    """Cada palavra do mapa aponta para o item da lista, que tem o áudio e a formação."""
    mapas = []
    for linha in (AQUI / "mapas.txt").read_text("utf8").splitlines():
        if linha and linha[0] != "#":
            zh, py, pt, en, dica, lista = linha.split("|")
            mapas.append({"id": zh, "zh": zh, "py": py, "som": pronuncia(py), "pt": pt, "en": en,
                          "dica": dica, "itens": [palavras[p] for p in lista.split()]})
    return mapas


def le_novidades():
    versoes = []
    for linha in (AQUI / "novidades.txt").read_text("utf8").splitlines():
        if linha[:1] == "@":
            versoes.append([*linha[1:].split("|"), []])
        elif linha and linha[0] != "#":
            versoes[-1][2].append(linha)
    return versoes


def dados():
    """Devolve as listas prontas e as palavras dos cards que precisam de áudio próprio."""
    d = {"frases": le("frases.txt", ""), "vocab": le("vocabulario.txt", "v")}
    itens = [f for temas in d.values() for t in temas for f in t["frases"]]
    palavras = {f["zh"]: f["id"] for m in ("frases", "vocab") for t in d[m] for f in t["frases"]}
    d["cenas"], d["falas"] = le_situacoes({f["zh"]: f["id"] for f in reversed(itens)})
    d["mapas"] = le_mapas(palavras)
    d["fotos"] = {palavras[zh]: f for zh, f in json.loads((AQUI / "fotos.json").read_text("utf8")).items()}
    d["versoes"] = le_novidades()
    itens += d["falas"]
    ja_tem = {}
    for f in itens:
        if f["id"][0] == "a":  # a voz da outra pessoa não serve para os cards
            continue
        ja_tem.setdefault(re.sub(r"\W", "", f["py"]).lower(), f["id"])
    novos = {}
    for f in itens:
        if "forma" not in f:
            continue
        cards = []
        for c, w, sig, *dentro in f["forma"]:
            som = ja_tem.get(w.lower())
            if not som:
                som = nome_do_som(w)
                novos.setdefault(som, (c, w))
            cards.append((c, w, sig, dentro[0] if dentro else [], som, pronuncia(w)))
        f["forma"] = cards
    for m in d["mapas"]:
        m["audio"] = ja_tem.get(m["py"]) or nome_do_som(m["py"])
        if m["audio"][0] == "p":
            novos.setdefault(m["audio"], (m["zh"], m["py"]))
    return d, novos


def seguro(x):
    return json.dumps(x, ensure_ascii=False).replace("</", "<\\/")


def main():
    d, novos = dados()
    nomes = [f["id"] for m in ("frases", "vocab") for t in d[m] for f in t["frases"]]
    nomes += [f["id"] for f in d["falas"]] + list(novos)
    sons = {f"{n}-{m}": base64.b64encode((AQUI.parent / f"audio/{n}-{m}.mp3").read_bytes()).decode()
            for n in nomes for m in ("n" if n[0] == "p" else "nl")}  # o lento dos cards é feito na página
    fotos = {f["arquivo"]: base64.b64encode((AQUI.parent / "fotos" / f["arquivo"]).read_bytes()).decode()
             for f in d["fotos"].values()}
    html = (AQUI / "pagina.html").read_text("utf8")
    html = html.replace("__ESS__", str(sum("ess" in f for t in d["frases"] for f in t["frases"])))
    html = html.replace("__DADOS__", seguro(d)).replace("__SONS__", seguro(sons))
    html = html.replace("__FOTOS__", seguro(fotos)).replace("__VERSAO__", d["versoes"][0][0])
    html = html.replace("__DATA__", d["versoes"][0][1][:5])
    (AQUI.parent / "index.html").write_text(html, "utf8")
    print(len(nomes), "itens,", len(sons), "áudios,", len(fotos), "fotos,", round(len(html) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
