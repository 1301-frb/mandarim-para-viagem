"""Transforma as linhas de desenho de ideogramas.txt em SVG, com os traços do caractere por cima."""
from pathlib import Path

COR = {"R": "#e0523f", "Y": "#ffd23f", "O": "#f29a3c", "G": "#8cc474", "D": "#4f9154", "B": "#8cc9ee", "N": "#4a86c0",
       "M": "#b9834f", "P": "#f7c99f", "C": "#c9c2bd", "W": "#ffffff", "K": "#3a2a28", "S": "#f3e2c8", "I": "#f6a9a9"}


def elipse(cor, x, y, rx, ry=None):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry or rx}" fill="{COR[cor]}"/>'


def linha(cor, largura, caminho):
    return f'<path d="{caminho}" fill="none" stroke="{COR[cor]}" stroke-width="{largura}"/>'


def cabeca(cor, x, y, r):
    x, y, r = int(x), int(y), int(r)
    olho, boca = r * .36, r * .4
    return (elipse(cor, x, round(y - r * .12), round(r * 1.12)) + elipse("P", x, round(y + r * .1), round(r * .92))
            + "".join(elipse("K", round(x + s * olho), y, round(r * .11)) for s in (-1, 1))
            + linha("K", round(r * .1), f"M{x - boca:.0f} {y + r * .4:.0f}Q{x} {y + r * .8:.0f} {x + boca:.0f} {y + r * .4:.0f}"))


def olho(x, y, r):
    return elipse("W", x, y, r) + elipse("K", x, y, round(int(r) * .55))


def pinheiro(x, y, largura, altura):
    x, y, l, a = map(int, (x, y, largura, altura))
    andar = "".join(f'M{x} {y + a * t:.0f}L{x + l * w / 2:.0f} {y + a * b:.0f}H{x - l * w / 2:.0f}Z'
                    for t, b, w in ((0, .42, .62), (.2, .66, .84), (.42, .86, 1)))
    return (f'<rect x="{x - l * .07:.0f}" y="{y + a * .8:.0f}" width="{l * .14:.0f}" height="{a * .2:.0f}" fill="{COR["M"]}"/>'
            f'<path d="{andar}" fill="{COR["G"]}"/>')


def figura(nome, x, y, escala, giro=0):
    """Chama uma figura de figuras.txt, que a página guarda uma vez só."""
    assert nome in FIGURAS, nome
    return f'<use href="#f-{nome}" transform="translate({x} {y})rotate({giro})scale({escala})"/>'


def peca(texto, tracos=()):
    tipo, *p = texto.split()
    if tipo == "o":
        return elipse(*p)
    if tipo == "r":
        cor, x, y, w, h, *canto = p
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{canto[0] if canto else 0}" fill="{COR[cor]}"/>'
    if tipo == "f":
        return f'<path d="{" ".join(p[1:])}" fill="{COR[p[0]]}"/>'
    if tipo == "t":
        return linha(p[0], p[1], " ".join(p[2:]))
    if tipo == "u":
        return linha(p[0], p[1], "".join(tracos[int(i) - 1] for i in p[2:]))
    return {"i": figura, "h": cabeca, "v": olho, "p": pinheiro}[tipo](*p)


def desenha(texto, tracos):
    """Devolve (o que vai atrás do caractere, os traços, o que vai na frente)."""
    atras, _, frente = texto.partition("/")
    return ["".join(peca(x, tracos) for x in parte.split(";") if x.strip()) for parte in (atras, frente)]


FIGURAS = {}
for _linha in (Path(__file__).parent / "figuras.txt").read_text("utf8").splitlines():
    if _linha[:1] != "#":
        _nome, _pecas = _linha.split("|")
        FIGURAS[_nome] = "".join(peca(x) for x in _pecas.split(";"))
