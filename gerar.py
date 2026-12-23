r"""Gera a página para o público (index.html) a partir de respostas.py, fichas.json (fichas.py) e modelo.html. Uso: python -X utf8 gerar.py"""
import html
import json
import subprocess
from pathlib import Path

from respostas import AREAS, RESPOSTAS, SB

AQUI = Path(__file__).resolve().parent
e = html.escape


def barra(valor: float, maior: float, cor: str, texto: str) -> str:
    return f'<span class="trilho"><span class="barra {cor}" style="width:{100 * valor / maior:.1f}%"></span><b>{e(texto)}</b></span>'


def grafico(g: tuple) -> str:
    tipo, titulo, nota = g[0], g[1], g[-1]
    if tipo == "barras":
        m = max(v for _, v, _, _ in g[2]); m = m or 1
        corpo = "".join(f'<li><span class="rot">{e(r)}</span>{barra(v, m, c, t)}</li>' for r, v, t, c in g[2])
    elif tipo == "duelo":
        (na, nb), linhas = g[2], g[3]; m = max(max(a, b) for _, a, b in linhas)
        corpo = "".join(f'<li class="par"><span class="rot">{e(r)}</span><span class="dois">{barra(a, m, "laranja", f"{a} {na}")}{barra(b, m, "azul", f"{b} {nb}")}</span></li>' for r, a, b in linhas)
    elif tipo == "nota":
        m = max(abs(v) for _, v in g[2]); corpo = ""
        for r, v in g[2]:
            t = ("+" if v > 0 else "−") + f"{abs(v):.2f}".replace(".", ",")
            larg = 50 * abs(v) / m * 0.72
            lado = f"right:50%;width:{larg:.1f}%" if v < 0 else f"left:50%;width:{larg:.1f}%"
            pos = f"right:calc({50 + larg:.1f}% + 6px)" if v < 0 else f"left:calc({50 + larg:.1f}% + 6px)"
            corpo += f'<li><span class="rot">{e(r)}</span><span class="eixo"><span class="barra {"laranja" if v < 0 else "azul"}" style="{lado}"></span><b style="{pos}">{t}</b></span></li>'
        return f'<figure><h3>{e(titulo)}</h3><p class="polos" aria-hidden="true"><span>← mais difícil</span><span>mais fácil →</span></p><ul class="graf">{corpo}</ul><figcaption>{e(nota)}</figcaption></figure>'
    else:
        corpo = "".join(f'<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in g[2])
        return f'<figure><h3>{e(titulo)}</h3><dl>{corpo}</dl>' + (f"<figcaption>{e(nota)}</figcaption>" if nota else "") + "</figure>"
    return f'<figure><h3>{e(titulo)}</h3><ul class="graf">{corpo}</ul>' + (f"<figcaption>{e(nota)}</figcaption>" if nota else "") + "</figure>"


def montar() -> None:
    (AQUI / "img").mkdir(exist_ok=True)
    logo = subprocess.run(["git", "-C", str(AQUI.parent / "StatsBomb_Open_Data"), "show", "origin/main:referencias/imagens/statsbomb_logo_capa.png"], capture_output=True, check=True).stdout
    (AQUI / "img" / "statsbomb_logo.png").write_bytes(logo)
    lista, artigos, indice = [], [], {}
    fichas = json.loads((AQUI / "fichas.json").read_text(encoding="utf-8"))
    ids = {a["id"] for a in AREAS}
    assert len({r["id"] for r in RESPOSTAS}) == len(RESPOSTAS)
    for r in RESPOSTAS:
        assert r["area"] in ids and r["id"] not in ids
        lista.append(f'<li data-id="{r["id"]}" data-area="{r["area"]}"><a href="#{r["id"]}"><span class="txt"><strong>{e(r["p"])}</strong><span class="curta">{e(r["r"])}</span></span>'
                     f'<span class="num"><b>{e(r["destaque"])}</b>{e(r["legenda"])}</span></a></li>')
        marca = '<img src="img/statsbomb_logo.png" alt="StatsBomb" width="130">' if r["repo"] == SB else ""
        artigos.append(f'<article id="{r["id"]}" tabindex="-1"><h2>{e(r["p"])}</h2><p class="resp">{e(r["r"])}</p>{"".join(grafico(g) for g in r["graficos"])}'
                       f'<h3>Para entender melhor</h3><ul class="pontos">{"".join(f"<li>{e(x)}</li>" for x in r["pontos"])}</ul><p class="cuidado"><b>Atenção:</b> {e(r["cuidado"])}</p>'
                       f'<p class="fonte">{marca}Fonte dos dados: {e(r["fonte"])}. <a href="{r["repo"]}#readme">Ver o estudo técnico, com o código</a></p></article>')
        graf = " ".join(str(x) for g in r["graficos"] for x in (g[1], *[i[0] for i in g[-2]], *([i[1] for i in g[2]] if g[0] == "lista" else []), g[-1]))
        indice[r["id"]] = {"m": r["busca"], "t": " ".join([graf, *r["pontos"]])}
    pag = (AQUI / "modelo.html").read_text(encoding="utf-8")
    areas = [{k: ([x.replace("{n}", str(len(fichas[a["id"]]))) for x in v] if isinstance(v, list) else v.replace("{n}", str(len(fichas.get(a["id"], [])))))
              for k, v in a.items()} if a["id"] in fichas else a for a in AREAS]
    abas = "".join(f'<button type="button" data-area="{a["id"]}" aria-pressed="false"><b>{e(a["nome"])}</b><span>{e(a["sub"])}</span></button>' for a in areas)
    js = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    for a, b in (("{{LISTA}}", "".join(lista)), ("{{ARTIGOS}}", "\n".join(artigos)), ("{{ABAS}}", abas), ("{{INDICE}}", js(indice)), ("{{AREAS}}", js(areas)), ("{{FICHAS}}", js(fichas))):
        assert pag.count(a) == 1, a
        pag = pag.replace(a, b)
    (AQUI / "index.html").write_text(pag, encoding="utf-8", newline="\n"); (AQUI / ".nojekyll").touch()
    print(len(RESPOSTAS), "respostas |", round(len(pag.encode()) / 1024), "KB")


if __name__ == "__main__":
    montar()
