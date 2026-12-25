"""Junta frases.txt, pagina.html e audio/*.mp3 em um único index.html que funciona sem internet."""
import base64
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
temas, sons, n = [], {}, 0
for linha in (AQUI / "frases.txt").read_text("utf8").splitlines():
    if not linha or linha[0] == "#":
        continue
    if linha[0] == "@":
        i, pt, en = linha[1:].split("|")
        temas.append({"id": i, "pt": pt, "en": en, "frases": []})
        continue
    n += 1
    zh, py, pt, en, nota = linha.lstrip("*").split("|")
    f = {"id": f"{n:03d}", "zh": zh, "py": py, "pt": pt, "en": en, "nota": nota}
    if linha[0] == "*":
        f["ess"] = 1
    temas[-1]["frases"].append(f)
    for m in "nl":
        k = f"{n:03d}-{m}"
        sons[k] = base64.b64encode((AQUI.parent / f"audio/{k}.mp3").read_bytes()).decode()

seguro = lambda x: json.dumps(x, ensure_ascii=False).replace("</", "<\\/")
html = (AQUI / "pagina.html").read_text("utf8")
html = html.replace("__ESS__", str(sum("ess" in f for t in temas for f in t["frases"])))
html = html.replace("__DADOS__", seguro(temas)).replace("__SONS__", seguro(sons))
(AQUI.parent / "index.html").write_text(html, "utf8")
print(n, "frases,", len(sons), "áudios,", round(len(html) / 1e6, 1), "MB")
