"""Gera os áudios que faltam: normal (-n) e lento (-l), a partir das listas em texto.

frases.txt vira audio/001-n.mp3, audio/001-l.mp3...; vocabulario.txt vira audio/v001-n.mp3...;
as falas novas de situacoes.txt viram audio/s-<código> (você) e audio/a-<código> (a outra pessoa);
as palavras dos cards viram audio/p-<pinyin>-n.mp3.

Voz: Kokoro v1.1-zh (licença Apache 2.0). A pronúncia vem direto do pinyin, então
o tom falado é o tom escrito. Cada áudio é ouvido por um reconhecedor de voz
(SenseVoice); se ele não entende, outra versão é gerada e fica a melhor.
Arquivos que já existem são mantidos: apague um para refazê-lo.

    pip install onnx onnxruntime sherpa-onnx pypinyin numpy     (e ffmpeg)
    python gerar_audio.py <kokoro-multi-lang-v1_1> <sherpa-onnx-sense-voice-...>

Modelos: https://github.com/k2-fsa/sherpa-onnx/releases (tts-models, asr-models)
"""
import difflib
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

import montar

AQUI = Path(__file__).resolve().parent
TOM = {"\u0304": 1, "\u0301": 2, "\u030c": 3, "\u0300": 4}
PONTO = ",.?!…"
VOZ = 59  # masculina, a do guia
VOZ_OUTRA = 20  # feminina, a da outra pessoa nas conversas
TAXA = 24000
PASSO = 120
QUADRO = 600  # amostras por unidade de duração do modelo
ESTICA = {"n": 1.0, "l": 1.55}
DUR = "/Cast_3_output_0"  # duração de cada fonema, dentro do modelo


def itens():
    """Devolve (nome do arquivo, mandarim, pinyin, voz)."""
    d, cards = montar.dados()
    for f in [f for m in ("frases", "vocab") for t in d[m] for f in t["frases"]] + d["falas"]:
        yield f["id"], f["zh"], f["py"], VOZ_OUTRA if f["id"][0] == "a" else VOZ
    for nome, (zh, py) in cards.items():
        yield nome, zh, py, VOZ
    for zh, (nome, py) in montar.partes_dos_numeros().items():
        yield nome, zh.strip("+"), py, VOZ


def roda_ffmpeg(a, *opcoes):
    """Passa o som pelo ffmpeg; devolve o que ele escreve na saída."""
    return subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(TAXA), "-ac", "1",
                           "-i", "-", *opcoes], input=a.astype(np.float32).tobytes(), check=True,
                          capture_output=True).stdout


def limpa_fim(a, folga):
    """Tira o chiado depois da última sílaba: em mandarim toda sílaba termina com voz."""
    q = np.lib.stride_tricks.sliding_window_view(np.pad(a, (240, 480)), 720)[::240]
    s = np.abs(np.fft.rfft(q * np.hanning(720))) ** 2
    f = np.fft.rfftfreq(720, 1 / TAXA)
    grave, agudo = s[:, (f > 70) & (f < 1200)].sum(1), s[:, f >= 2500].sum(1)
    forca = np.sqrt(grave / grave.max())
    fim = np.flatnonzero((forca > 0.1) & (grave > 1.5 * agudo))[-1] + 2 + folga
    a = a[:fim * 240].copy()
    n = min(960, len(a))
    a[-n:] *= np.linspace(1, 0, n)
    return np.pad(a, (0, 2400))


def silabas(palavra, validas):
    """'Xièxie' -> [('xie', 4), ('xie', 5)]; erro se algo não for pinyin."""
    base, tons = [], {}
    for c in unicodedata.normalize("NFD", palavra.lower()):
        if c in TOM:
            tons[len(base) - 1] = TOM[c]
        elif c == "\u0308":
            base[-1] = "v"
        else:
            base.append(c)
    s = "".join(base)

    def corta(i):
        if i == len(s):
            return []
        for n in range(min(6, len(s) - i), 0, -1):
            t = [tons[k] for k in range(i, i + n) if k in tons]
            if s[i:i + n] in validas and len(t) <= 1:
                resto = corta(i + n)
                if resto is not None:
                    return [(s[i:i + n], t[0] if t else 5)] + resto
        return None

    if "'" in s:  # shí'èr: o apóstrofo separa as sílabas
        return [x for p in palavra.split("'") for x in silabas(p, validas)]
    r = corta(0)
    if r is None:
        raise ValueError(f"pinyin inválido: {palavra}")
    return r


def carrega(pasta):
    """Lê os códigos do modelo e como cada sílaba é escrita em fonemas."""
    from pypinyin import Style, pinyin
    ids, fon = {}, {}
    for l in (pasta / "tokens.txt").read_text("utf8").splitlines():
        s, i = l.rsplit(" ", 1)
        ids[s or " "] = int(i)
    for l in (pasta / "lexicon-zh.txt").read_text("utf8").splitlines():
        c, *t = l.split()
        if len(c) == 1 and t and t[-1] in "12345":
            p = pinyin(c, style=Style.TONE3, neutral_tone_with_five=True)[0][0]
            if p[:-1].isalpha() and p[-1] == t[-1]:
                fon.setdefault(p[:-1].replace("ü", "v"), t[:-1])
    fon.setdefault("shei", fon["shi"][:1] + fon["gei"][1:])  # 谁: o dicionário só traz shuí
    return ids, fon


def fonemas(py, fon):
    partes = [t if t in PONTO else [list(x) for x in silabas(t, fon)]
              for t in re.findall(r"[^\s,.?!…]+|[,.?!…]", py)]
    plano = [x for p in partes for x in ([p] if isinstance(p, str) else p)]
    # Dois terceiros tons seguidos: o primeiro é falado como segundo tom.
    for a, b in reversed(list(zip(plano, plano[1:]))):
        if isinstance(a, list) and isinstance(b, list) and a[1] == 3 and b[1] in (3, "3>2"):
            a[1] = "3>2"
    saida = []
    for i, p in enumerate(partes):
        if isinstance(p, str):
            saida.append("." if p == "…" else p)
            continue
        if i and isinstance(partes[i - 1], list):
            saida.append("/")
        for s, t in p:
            saida += fon[s] + ["2" if t == "3>2" else str(t)]
    return saida if saida[-1] in ",.?!" else saida + ["."]


def prepara(pasta):
    """Abre o modelo com as durações expostas, para poder controlá-las."""
    import onnx
    import onnxruntime as ort
    op = ort.SessionOptions()
    op.intra_op_num_threads = 1
    tipo = onnx.TensorProto.INT64
    sessoes = []
    for modo in ("le", "usa"):
        arq = pasta / f"model-{modo}-duracao.onnx"
        if not arq.exists():
            m = onnx.load(str(pasta / "model.onnx"))
            if modo == "le":
                m.graph.output.append(onnx.helper.make_tensor_value_info(DUR, tipo, None))
            else:
                for n in m.graph.node:
                    for k, i in enumerate(n.input):
                        if i == DUR:
                            n.input[k] = "duracao"
                m.graph.input.append(onnx.helper.make_tensor_value_info("duracao", tipo, [1, None]))
            onnx.save(m, str(arq))
        sessoes.append(ort.InferenceSession(str(arq), op))
    return sessoes


def main():
    import sherpa_onnx
    from pypinyin import lazy_pinyin
    pasta, asr = Path(sys.argv[1]), Path(sys.argv[2])
    destino = AQUI.parent / "audio"
    destino.mkdir(exist_ok=True)
    ids, fon = carrega(pasta)
    le, usa = prepara(pasta)
    estilos = np.fromfile(pasta / "voices.bin", np.float32).reshape(-1, 510, 1, 256)
    rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(asr / "model.int8.onnx"), tokens=str(asr / "tokens.txt"), language="zh", num_threads=1)

    voltas = [[[ids[x] for x in fonemas(q, fon)] for q in par] for par in (
        ("Tā shuō.", "Hǎo de."), ("Tā shuō.", "Duì."), ("Nǐ kàn.", "Bú duì."), ("Hǎo.", "Kěyǐ."))]

    def som(cod, voz, volta, ritmo, pausa, estica, curta, rente):
        """Fala a frase no meio de outras duas e recorta só ela.

        Sozinha, uma frase curta faz o modelo inventar sons no começo e no fim.
        """
        antes, depois = volta
        tudo = antes + cod + depois
        ent = {"tokens": np.array([[0, *tudo, 0]], np.int64), "style": estilos[voz][len(tudo) - 1],
               "speed": np.array([ritmo], np.float32)}
        d = le.run([DUR], ent)[0].ravel().astype(float)
        i = len(antes) + 1
        j = i + len(cod)
        d[i:j - 2] *= estica
        if curta:  # uma sílaba sozinha sai rápida demais: alonga também o fim dela
            d[i:j - 2] *= 1.6
            d[j - 2] = max(d[j - 2], 4) * 1.6
        d[i - 1] = d[j - 1] = pausa
        d = np.maximum(1, np.round(d)).astype(np.int64)
        a = usa.run([usa.get_outputs()[0].name], ent | {"duracao": d.reshape(1, -1)})[0].ravel()
        # Corta no ponto mais silencioso de cada pausa.
        c = np.cumsum(d) * QUADRO // PASSO
        v = np.array([np.sqrt((a[k:k + 480] ** 2).mean()) for k in range(0, len(a) - 480, PASSO)])

        def quieto(x, y):
            t = v[x:y]
            return x + np.flatnonzero(t <= max(t.min() * 1.5, 0.002))

        fim = quieto(c[j - 2], c[j - 1])[0]
        if rente:  # o modelo às vezes põe um "de" fraco na pausa: corta no vale onde a última sílaba acaba
            fim = c[j - 2] - 14 + np.argmin(v[c[j - 2] - 14:c[j - 2] + 4])
        a = a[quieto(c[i - 2], c[i - 1])[-1] * PASSO:fim * PASSO + 480].copy()
        a[:240] *= np.linspace(0, 1, 240)
        a[-480:] *= np.linspace(1, 0, 480)
        return np.pad(a / np.abs(a).max() * 0.89, (1200, 2400))

    def nota(a, texto):
        b = np.interp(np.arange(0, len(a), 1.5), np.arange(len(a)), a)
        s = rec.create_stream()
        s.accept_waveform(16000, np.pad(b, 4800).astype(np.float32))
        rec.decode_stream(s)
        lido = re.sub(r"\W", "", s.result.text)
        return difflib.SequenceMatcher(None, lazy_pinyin(texto), lazy_pinyin(lido)).ratio(), lido

    def gera(tarefa):
        nome, zh, py, voz = tarefa
        cod = [ids[x] for x in fonemas(py, fon)]
        texto, normal = re.sub(r"\W", "", zh), None
        for modo in "nl":
            arq = destino / f"{nome}-{modo}.mp3"
            if arq.exists():
                continue
            melhor = None
            if modo == "l" and nome[0] in montar.SEM_LENTO:  # a página toca o normal mais devagar
                continue
            for (ritmo, pausa), volta in product(((1, 8), (0.95, 10), (0.9, 8)) if nome[0] == "n" else ((0.85, 8), (0.8, 10), (0.75, 8)), voltas):
                bruto = som(cod, voz, volta, ritmo, pausa, ESTICA[modo], len(zh) == 1 and nome.startswith("p-"),
                            nome[0] == "n" or len(zh) == 1)
                for folga in (3, 0):
                    a = limpa_fim(bruto, folga)
                    if modo == "l" and normal:
                        razao = (len(a) - 3600) / normal  # desconta o silêncio das pontas
                        if razao < 1.45:
                            a = np.frombuffer(roda_ffmpeg(a, "-af", f"rubberband=tempo={razao / 1.55:.3f}:formant=preserved",
                                                          "-f", "f32le", "-"), np.float32)
                    p, lido = nota(a, texto)
                    if melhor is None or p > melhor[0]:
                        melhor = (p, lido, a)
                    if p == 1:
                        break
                if melhor[0] == 1:
                    break
            if melhor[0] < 1:
                print(f"{nome}-{modo} {zh} ouvido como {melhor[1]!r}", flush=True)
            if modo == "n":
                normal = len(melhor[2]) - 3600
            roda_ffmpeg(melhor[2], "-b:a", "32k", str(arq))

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(gera, list(itens())))


if __name__ == "__main__":
    main()
