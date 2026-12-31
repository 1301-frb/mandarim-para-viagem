"""Junta as listas, pagina.html, audio/*.mp3 e fotos/ em um único index.html que funciona sem internet."""
import base64
import hashlib
import json
import re
import unicodedata
from pathlib import Path

import desenho
from pronuncia import pronuncia, silabas, todas_as_silabas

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
    sils, saida = [s for w in py.split() for s in todas_as_silabas(w)] if re.search("[' ]", py) else silabas(py, len(zh)), []
    for p in texto.split(" + "):
        c, sig = p.split(" ", 1)
        saida.append((c, re.sub(r"(?<=\w)(?=[A-Z])", " ", "".join(sils[:len(c)])), sig))  # Cáo Cāo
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


NOMES = {"中文", "英语", "英文", "中国", "北京", "巴西人", "支付宝", "微信", "小美", "长城"}  # pinyin com maiúscula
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


SEM_LENTO = "pvgn"  # cards, vocabulário, gramática e partes de números: a página toca o normal mais devagar
TOM = {"\u0304": 1, "\u0301": 2, "\u030c": 3, "\u0300": 4}


def nome_do_som(py):
    """'shǒujī' -> 'p-sho3uji1': um nome de arquivo sem acentos para cada pronúncia."""
    saida = ""
    for c in unicodedata.normalize("NFD", py.lower()):
        saida += str(TOM[c]) if c in TOM else "v" if c == "\u0308" else c
    return "p-" + saida.replace("uv", "v").replace(" ", "")


def partes_dos_numeros():
    """Pedaços que a página emenda para falar qualquer número: {'三百': (id, pinyin)}.

    O "+" marca o 百 antes de outro terceiro tom (五, 九), quando ele é falado como bái.
    """
    um = dict(zip("零一二三四五六七八九", "líng yī èr sān sì wǔ liù qī bā jiǔ".split()))
    fala = {**um, "十": "shí", "万": "wàn", "亿": "yì", "一万": "yíwàn", "一亿": "yíyì", "两万": "liǎngwàn", "两亿": "liǎngyì",
            "五万": "wǔwàn", "十三": "shísān", "十四": "shísì", "十六": "shíliù", "十五": "shíwǔ", "五十五万": "wǔshíwǔ wàn", "十四万": "shísì wàn", "十五万": "shíwǔ wàn"}
    for c in "一二三四五六七八九":
        fala[c + "十"] = um[c] + "shí"
        if c != "一":
            for u in "三四五":
                fala[c + "十" + u] = um[c] + "shí" + um[u]
    for c in "一二两三四五六七八九":
        py = {"一": "yì", "两": "liǎng"}.get(c) or um[c]
        fala[c + "百"] = py + "bǎi"
        fala[c + "百+"] = {"wǔ": "wú", "jiǔ": "jiú", "liǎng": "liáng"}.get(py, py) + "bái"
        if c != "二":
            fala[c + "千"] = py + "qiān"
    return {zh: ("n" + nome_do_som(py)[1:], py) for zh, py in fala.items()}


def nova_fala(falas, campos, voz):
    """Guarda a fala e devolve o id, que vem do texto: mudar a ordem das listas não troca os áudios."""
    zh, py, pt, en = campos
    i = f"{voz}-{hashlib.sha1((zh + py).encode()).hexdigest()[:8]}"
    falas.setdefault(i, {"id": i, "zh": zh, "py": py, "som": pronuncia(py), "pt": pt, "en": en, "nota": "",
                         "forma": cards_de(zh, py)})
    return i


def le_situacoes(ja_existe, falas):
    """Devolve as conversas; 'ja_existe' vai de mandarim para o id da frase do guia."""
    cenas, passo = [], None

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
                passo["fala"] = nova_fala(falas, campos, "a")
                continue
            *campos, destino = campos
            if len(campos) > 1:
                ja_existe[campos[0]] = nova_fala(falas, campos, "s")
            passo["respostas"].append([ja_existe[campos[0]], destino, int(linha[0] == "-")])
    for c in cenas:
        alvos = {d for p in c["passos"].values() for _, d, serve in p["respostas"] if serve}
        if alvos | {"1"} != set(c["passos"]):
            raise SystemExit(f"passos soltos em {c['id']}: {alvos ^ set(c['passos'])}")
    return cenas


def com_audio(campos, ja_existe, falas):
    """Usa a frase que já existe ou cria uma; a tradução vai junto, porque muda com o tempo da história."""
    zh, _, pt, en = campos
    if zh not in ja_existe:
        ja_existe[zh] = nova_fala(falas, campos, "g")
    return [ja_existe[zh], pt, en]


def le_caracteres(usados):
    """Explica de onde vem cada caractere; quem não tem explicação confiável fica de fora."""
    partes, letras, parte = {}, {}, ""
    for linha in (AQUI / "caracteres.txt").read_text("utf8").splitlines():
        if linha[:1] == "[":
            parte = linha
        elif not linha or linha[0] == "#":
            continue
        elif parte == "[partes]":
            c, nome = linha.split("=")
            partes[c] = nome
        elif parte == "[som]":
            for c, ideia, som, *py in linha.split():
                pista = "dava a pista do som no chinês antigo" if py[-1] == "*" else "dá a pista do som"
                letras[c] = f"{ideia} ({partes[ideia]}) dá a ideia; {som} ({''.join(py).strip('*')}) {pista}."
        else:
            c, texto = linha.split("|")
            letras[c] = texto
    return {c: t for c, t in letras.items() if c in usados}


def le_historias(ja_existe, falas):
    historias = []
    for linha in (AQUI / "historias.txt").read_text("utf8").splitlines():
        if linha[:1] == "@":
            i, pt, en, texto = linha[1:].split("|")
            historias.append({"id": i, "pt": pt, "en": en, "texto": texto, "tempos": [[], [], []]})
            vez = 0
        elif linha and linha[0] != "#":
            historias[-1]["tempos"][vez % 3].append(com_audio(linha.split("|"), ja_existe, falas))
            vez += 1
    return historias


def antes_do_4(py):
    """不 vira bú antes de sílaba de quarto tom."""
    tons = [TOM[c] for c in unicodedata.normalize("NFD", py) if c in TOM]
    return "bú" if tons[0] == 4 else "bù"


def formas_do_verbo(linha):
    v, py, obj, opy, pt, opt, en, oen, sem = linha.split("|")
    p, pas, ja, ger, fut, voce = pt.split(",")
    e, epas, epart, eger = en.split(",")
    formas = [
        ("Presente", f"我{v}{obj}。", f"Wǒ {py} {opy}.", f"Eu {p} {opt}.", f"I {e} {oen}."),
        ("Agora mesmo", f"我在{v}{obj}。", f"Wǒ zài {py} {opy}.", f"Estou {ger} {opt}.", f"I am {eger} {oen}."),
        ("Passado", f"我{v}了{obj}。", f"Wǒ {py} le {opy}.", f"Eu {pas} {opt}.", f"I {epas} {oen}."),
        ("Já fiz alguma vez", f"我{v}过{obj}。", f"Wǒ {py} guo {opy}.", f"Eu já {ja} {opt} alguma vez.",
         f"I have {epart} {oen} before."),
        ("Futuro", f"我会{v}{obj}。", f"Wǒ huì {py} {opy}.", f"{fut} {opt}.", f"I will {e} {oen}."),
        ("Não", f"我不{v}{obj}。", f"Wǒ {antes_do_4(py)} {py} {opy}.", f"Eu não {p} {opt}.", f"I don't {e} {oen}."),
        ("Não, no passado", f"我没{v}{obj}。", f"Wǒ méi {py} {opy}.", f"Eu não {pas} {opt}.",
         f"I didn't {e} {oen}."),
        ("Pergunta", f"你{v}{obj}吗？", f"Nǐ {py} {opy} ma?", f"Você {voce} {opt}?",
         f"Do you {e} {oen.replace('my', 'your')}?"),
    ]
    return [f for f in formas if not (sem == "agora" and f[0] == "Agora mesmo")]


def graus_do_adjetivo(linha):
    a, py, pt, mais, omais, en, comp, sup = linha.split("|")
    return [
        ("Muito", f"很{a}。", f"Hěn {py}.", f"Muito {pt}.", f"Very {en}."),
        ("Mais", f"更{a}。", f"Gèng {py}.", f"{mais.capitalize()}.", f"{comp.capitalize()}."),
        ("O mais", f"最{a}。", f"Zuì {py}.", f"{omais.capitalize()}.", f"{sup.capitalize()}."),
        ("Demais", f"太{a}了。", f"Tài {py} le.", f"{pt.capitalize()} demais.", f"Too {en}."),
        ("Não", f"不{a}。", f"{antes_do_4(py).capitalize()} {py}.", f"Não é {pt}.", f"Not {en}."),
    ]


def le_temas(ja_existe, palavras, falas):
    """Cada item é [tipo, ...]: 'p' palavra, 'e' exemplo, 'v' verbo ou adjetivo com suas formas, 't' explicação."""
    grupos, a_mao = [], None

    def poe(formas):
        return [[f[0], *com_audio(f[1:], ja_existe, falas)] for f in formas]

    for linha in (AQUI / "temas.txt").read_text("utf8").splitlines():
        tipo, resto = linha[:1], linha[2:]
        if tipo == "&":
            nome, texto = resto.split("|")
            grupos.append({"pt": nome, "texto": texto, "temas": []})
        elif tipo == "@":
            i, pt, en, texto = linha[1:].split("|")
            itens = []
            grupos[-1]["temas"].append({"id": i, "pt": pt, "en": en, "texto": texto, "itens": itens})
        elif tipo == "=":
            itens += [["p", palavras[p]] for p in resto.split()]
        elif tipo == "t":
            itens.append(["t", *resto.split("|")])
        elif tipo == "m":
            itens.append(["m"])
        elif tipo == ">":
            itens.append(["e", *com_audio(resto.split("|"), ja_existe, falas)])
        elif tipo in ("v", "a"):
            formas = formas_do_verbo(resto) if tipo == "v" else graus_do_adjetivo(resto)
            itens.append(["v", palavras[resto.split("|")[0]], poe(formas)])
        elif tipo == "f":
            a_mao = []
            itens.append(["v", palavras[resto], a_mao])
        elif tipo and tipo != "#":
            a_mao += poe([linha.split("|")])
    return grupos


def le_mapas(palavras):
    """Cada palavra do mapa aponta para o item da lista, que tem o áudio e a formação."""
    mapas = []
    for linha in (AQUI / "mapas.txt").read_text("utf8").splitlines():
        if linha and linha[0] != "#":
            zh, py, pt, en, dica, lista = linha.split("|")
            mapas.append({"id": zh, "zh": zh, "py": py, "som": pronuncia(py), "pt": pt, "en": en,
                          "dica": dica, "itens": [palavras[p] for p in lista.split()]})
    return mapas


def le_ideogramas(vocab):
    """Cada caractere com um desenho atrás dos seus traços e palavras do vocabulário que o usam."""
    tracos = json.loads((AQUI / "tracos.json").read_text("utf8"))
    grupos, linhas = [], (AQUI / "ideogramas.txt").read_text("utf8").splitlines()
    for linha in linhas:
        if linha[:1] == "@":
            i, pt, en = linha[1:].split("|")
            grupos.append({"id": i, "pt": pt, "en": en, "itens": []})
            ficha = None
        elif linha[:1] == "#":
            continue
        elif ficha is None:
            ficha = linha.split("|")
        else:
            zh, py, pt, en, texto = ficha
            atras, frente = desenho.desenha(linha, tracos[zh])
            palavras = [f["id"] for f in vocab if zh in f["zh"] and 1 < len(f["zh"]) < 5]
            grupos[-1]["itens"].append({"zh": zh, "py": py, "som": pronuncia(py), "pt": pt, "en": en, "texto": texto,
                                        "desenho": [atras, "".join(tracos[zh]), frente],
                                        "tinta": 46 if len(tracos[zh]) < 8 else 38 if len(tracos[zh]) < 12 else 32, "palavras": palavras[:3]})
            ficha = None
    return grupos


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
    ja_existe, falas = {f["zh"]: f["id"] for f in reversed(itens)}, {}
    d["cenas"] = le_situacoes(ja_existe, falas)
    d["historias"] = le_historias(ja_existe, falas)
    d["grupos"] = le_temas(ja_existe, palavras, falas)
    # Cada palavra do vocabulário e cada número mora em um tema só.
    usadas = [x[1] for g in d["grupos"] for t in g["temas"] for x in t["itens"] if x[0] in "pv"]
    todas = [palavras[f["zh"]] for m in ("vocab", "frases") for t in d[m] if m == "vocab" or t["id"] == "numeros"
             for f in t["frases"]]
    errados = [zh for zh, i in palavras.items() if usadas.count(i) != todas.count(i)]
    if errados:
        raise SystemExit(f"palavras sem tema ou repetidas em temas.txt: {errados}")
    d["falas"] = list(falas.values())
    d["mapas"] = le_mapas(palavras)
    d["ideogramas"] = le_ideogramas([f for t in d["vocab"] for f in t["frases"]])
    d["figuras"] = "".join(f'<g id="f-{nome}">{svg}</g>' for nome, svg in desenho.FIGURAS.items())
    sozinhos = [x for g in d["ideogramas"] for x in g["itens"]]
    d["fotos"] = {palavras[zh]: f for zh, f in json.loads((AQUI / "fotos.json").read_text("utf8")).items()}
    d["versoes"] = le_novidades()
    itens += d["falas"]
    d["numeros"] = {zh: i for zh, (i, _) in partes_dos_numeros().items()}
    d["letras"] = le_caracteres({c for f in itens + sozinhos for c in f["zh"]})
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
    for m in d["mapas"] + sozinhos:
        m["audio"] = ja_tem.get(m["py"]) or nome_do_som(m["py"])
        if m["audio"][0] == "p":
            novos.setdefault(m["audio"], (m["zh"], m["py"]))
    return d, novos


def seguro(x):
    return json.dumps(x, ensure_ascii=False).replace("</", "<\\/")


def main():
    d, novos = dados()
    nomes = [f["id"] for m in ("frases", "vocab") for t in d[m] for f in t["frases"]]
    nomes += [f["id"] for f in d["falas"]] + list(novos) + list(d["numeros"].values())
    sons = {f"{n}-{m}": base64.b64encode((AQUI.parent / f"audio/{n}-{m}.mp3").read_bytes()).decode()
            for n in nomes for m in ("n" if n[0] in SEM_LENTO else "nl")}
    fotos = {f["arquivo"]: base64.b64encode((AQUI.parent / "fotos" / f["arquivo"]).read_bytes()).decode()
             for f in d["fotos"].values()}
    html = (AQUI / "pagina.html").read_text("utf8")
    html = html.replace("__ESS__", str(sum("ess" in f for t in d["frases"] for f in t["frases"])))
    html = html.replace("__DADOS__", seguro(d)).replace("__SONS__", seguro(sons))
    html = html.replace("__FOTOS__", seguro(fotos)).replace("__VERSAO__", d["versoes"][0][0])
    html = html.replace("__DATA__", d["versoes"][0][1][:5])
    # O app compara este código com o de versao.json para saber se há versão nova.
    codigo = hashlib.sha1(html.encode()).hexdigest()[:12]
    html = html.replace("__ID__", codigo)
    (AQUI.parent / "index.html").write_text(html, "utf8")
    (AQUI.parent / "versao.json").write_text(json.dumps({"versao": d["versoes"][0][0], "id": codigo,
                                                         "bytes": len(html.encode())}) + "\n", "utf8")
    print(len(nomes), "itens,", len(sons), "áudios,", len(fotos), "fotos,", round(len(html) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
