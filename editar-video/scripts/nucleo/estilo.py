"""Cores, fonte, logo e nome da pessoa. Ficam guardados para os próximos vídeos."""
import colorsys
import re
import shutil
from pathlib import Path

from .comum import FONTES, Problema, casa, gravar, ler

PADRAO = {"principal": "#1D45F2", "destaque": "#FFC83A", "neon": "#62DCFF", "fonte": None, "logo": None, "nome": None, "profissao": None}


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexa(c):
    return "#%02X%02X%02X" % tuple(int(round(min(255, max(0, x)))) for x in c)


def luz(h):
    c = [x / 255 for x in rgb(h)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def contraste(a, b):
    x, y = sorted((luz(a), luz(b)), reverse=True)
    return (x + .05) / (y + .05)


def _hls(h, l, s):
    return hexa([255 * x for x in colorsys.hls_to_rgb(h, l, s)])


def paleta(e=None) -> dict:
    """Todas as cores saem da cor principal. O texto claro sempre tem contraste de 4,5 para 1."""
    e = {**PADRAO, **{k: v for k, v in (e or carregar()).items() if v}}
    p = e["principal"].upper()
    if p == PADRAO["principal"]:
        cores = {"principal": p, "aceso": p, "vivo": "#2A56FF", "linha": "#5F8DFF", "fundo": "#030817", "fundo2": "#0B1B4D", "vidro": "#061034", "apoio": "#C3D9FF", "texto": "#EAF3FF"}
    else:
        h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in rgb(p)])
        s = min(s, .92)
        aceso = p
        while contraste(aceso, "#FFFFFF") < 4.8:   # cor clara demais para receber texto branco: escurece o painel aceso
            r, g, b = rgb(aceso)
            aceso = hexa((r * .94, g * .94, b * .94))
        while contraste(aceso, _hls(h, .045, s * .75)) < 1.7:   # cor quase preta: clareia, para o painel aceso aparecer
            r, g, b = rgb(aceso)
            aceso = hexa((r * 1.06 + 3, g * 1.06 + 3, b * 1.06 + 3))
        cores = {"principal": p, "aceso": aceso, "vivo": _hls(h, max(.5, min(l, .6)), s), "linha": _hls(h, .68, s * .9), "fundo": _hls(h, .045, s * .75), "fundo2": _hls(h, .16, s * .75),
                 "vidro": _hls(h, .1, s * .75), "apoio": _hls(h, .87, s * .8), "texto": _hls(h, .955, s * .7)}
    neon = e["neon"] if (e["neon"].upper() != PADRAO["neon"] or p == PADRAO["principal"]) else None
    if not neon:
        h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in rgb(p)])
        neon = _hls(h, .7, max(.6, min(1, s)) if s > .08 else 0)
    cores.update(neon=neon, destaque=e["destaque"].upper())
    return cores


def caminho() -> Path:
    return casa() / "estilo.json"


def carregar() -> dict:
    return {**PADRAO, **(ler(caminho()) or {})}


def _cor(v, qual):
    v = v.strip()
    nomes = {"azul": "#1D45F2", "vermelho": "#D7263D", "laranja": "#E8590C", "amarelo": "#FFC83A", "verde": "#0E9F6E", "roxo": "#6D28D9", "rosa": "#DB2777", "preto": "#27272A", "cinza": "#52525B", "dourado": "#D4A017", "branco": "#F4F4F5", "ciano": "#0891B2", "vinho": "#7F1D3A", "marrom": "#7C4A21"}
    if v.lower() in nomes:
        return nomes[v.lower()]
    if re.fullmatch(r"#?[0-9a-fA-F]{3}", v):
        v = "".join(c * 2 for c in v.lstrip("#"))
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", v):
        raise Problema(f"não entendi a cor {qual}: {v}", "use um código como #1D45F2 ou um nome simples, como azul, laranja ou roxo.")
    return "#" + v.lstrip("#").upper()


def mudar(**novo) -> dict:
    e = carregar()
    for k, v in novo.items():
        if v is None:
            continue
        if v == "":
            e[k] = PADRAO[k]
        elif k in ("principal", "destaque", "neon"):
            e[k] = _cor(v, k)
        elif k in ("fonte", "logo"):
            p = Path(v).expanduser()
            tipos = {"fonte": {".ttf", ".otf"}, "logo": {".png", ".jpg", ".jpeg", ".webp"}}[k]
            if not p.exists() or p.suffix.lower() not in tipos:
                raise Problema(f"não consegui usar o arquivo de {k}: {p}", f"confira o caminho. Aceito: {', '.join(sorted(tipos))}." + (" O ideal é PNG com fundo transparente." if k == "logo" else ""))
            if k == "fonte":
                from PIL import ImageFont
                try:
                    ImageFont.truetype(str(p), 40).getlength("ação")
                except OSError:
                    raise Problema(f"o arquivo {p.name} não abre como fonte.", "use outro arquivo TTF ou OTF.")
            d = casa() / "estilo" / f"{k}{p.suffix.lower()}"
            d.parent.mkdir(parents=True, exist_ok=True)
            if p.resolve() != d.resolve():
                shutil.copyfile(p, d)
            e[k] = str(d)
        else:
            e[k] = v.strip()
    gravar(caminho(), e)
    return e


def fontes(e=None) -> dict:
    """Arquivos usados nas animações e nos textos desenhados sobre a pessoa."""
    e = e or carregar()
    f = Path(e["fonte"]) if e.get("fonte") else None
    propria = str(f) if f and f.exists() else None
    return {"forte": propria or str(FONTES / "BarlowSemiCondensed-Bold.ttf"), "media": propria or str(FONTES / "BarlowSemiCondensed-SemiBold.ttf"),
            "normal": propria or str(FONTES / "BarlowSemiCondensed-Regular.ttf"), "dados": str(FONTES / "JetBrainsMono-VF.ttf")}
