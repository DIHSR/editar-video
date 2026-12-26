"""Legenda palavra por palavra, desenhada direto no quadro (vídeos longos não esperam por animação)."""
import re

from PIL import Image, ImageDraw, ImageFilter

from .desenho import cabe, colar, letra, pronta, volta
from .estilo import rgb

LIGACAO = set("a o as os um uma e de do da dos das em no na nos nas com para pra por pelo pela que se ou ao à às meu minha seu sua como mais muito não nem".split())


def grupos(palavras, em_pe):
    """Frases curtas: quebra na pontuação, na pausa e quando a linha enche."""
    out, max_l, max_p = [], 19 if em_pe else 32, 4 if em_pe else 6
    for w in palavras:
        t = re.sub(r"[.,;:…\"“”]+$", "", w["p"]).strip("\"“” ")
        if not t:
            continue
        novo = {"t": t, "s": w["s"], "e": w["e"], "fim": bool(re.search(r"[.!?,;:…]$", w["p"]))}
        g = out[-1] if out else None
        if g and not g[-1]["fim"] and w["s"] - g[-1]["e"] < .45 and len(g) < max_p and sum(len(x["t"]) + 1 for x in g) + len(t) <= max_l:
            g.append(novo)
        else:
            out.append([novo])
    for g, p in zip(out, out[1:]):   # palavra pequena no fim da linha passa para a próxima
        while len(g) > 1 and not g[-1]["fim"] and g[-1]["t"].lower() in LIGACAO and p[0]["s"] - g[-1]["e"] < .45 and len(p) <= max_p and sum(len(x["t"]) + 1 for x in p) + len(g[-1]["t"]) <= max_l + 2:
            p.insert(0, g.pop())
    return out


class Legenda:
    def __init__(self, plano, e):
        W, H = plano.proj.W, plano.proj.H
        self.W, self.y, self.em_pe = W, H * (.755 if H > W else .875), H > W
        self.g, self.c, self.C, self.im = grupos(e["palavras"], self.em_pe), plano.cores, plano.fontes["forte"], {}
        self.tam = 96 if self.em_pe else 80

    def _imagem(self, i, j):
        if (i, j) not in self.im:
            if len(self.im) > 40:
                self.im.clear()
            ws = [w["t"] for w in self.g[i]]
            tam = cabe(self.C, "  ".join(ws), self.tam, int(self.W * (.9 if self.em_pe else .8)))
            f, esp = letra(self.C, tam), tam * .27
            larg = [f.getlength(w) for w in ws]
            w, h, m = int(sum(larg) + esp * (len(ws) - 1)) + 80, int(tam * 1.34) + 60, 40
            txt, box = Image.new("RGBA", (w, h), (0, 0, 0, 0)), Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d, b, x, yc = ImageDraw.Draw(txt), ImageDraw.Draw(box), float(m), h / 2
            for k, (p, l) in enumerate(zip(ws, larg)):
                if k == j:
                    b.rounded_rectangle((x - tam * .16, yc - tam * .6, x + l + tam * .16, yc + tam * .6), tam * .12, fill=(*rgb(self.c["aceso"]), 255))
                d.text((x, yc), p, font=f, fill=(255, 255, 255, 255), anchor="lm")
                x += l + esp
            escuro = Image.new("RGBA", (w, h), (*rgb(self.c["fundo"]), 0))
            a = txt.getchannel("A")
            s = a.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, int(v * 1.7)))
            escuro.putalpha(s)
            self.im[i, j] = pronta(Image.alpha_composite(Image.alpha_composite(escuro, box), txt))
        return self.im[i, j]

    def desenhar(self, f, t):
        """t em segundos desde o começo do efeito. Devolve a caixa ocupada."""
        for i, g in enumerate(self.g):
            prox = self.g[i + 1][0]["s"] if i + 1 < len(self.g) else 1e9
            if g[0]["s"] - .04 <= t < min(prox - .04, g[-1]["e"] + .4):
                j = max((k for k, w in enumerate(g) if w["s"] - .04 <= t), default=0)
                im, k = self._imagem(i, j), .86 + .14 * volta((t - g[0]["s"] + .06) / .16)
                h, w = im.shape[:2]
                x, y = (self.W - w * k) / 2, self.y - h * k / 2
                colar(f, im, x, y, 1, k)
                return x + 36, y + 24, x + w * k - 36, y + h * k - 24
        return None
