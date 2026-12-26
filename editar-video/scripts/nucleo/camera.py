"""Câmera virtual: aproximação lenta, zoom que segue o rosto e espaço para os painéis."""
import numpy as np

from .catalogo import E
from .medir import PASSO, suave


def _dentro(n, a, b):
    return slice(max(0, int(a)), min(n, int(b)))


class Camera:
    """Para cada quadro final: zoom z e deslocamento (ox, oy). Ponto na tela = z * ponto na base + (ox, oy)."""

    def __init__(self, proj, tempo, rosto, efeitos):
        n, W, H, bw, bh = tempo.quadros, proj.W, proj.H, proj.bw, proj.bh
        self.W, self.H, self.n = W, H, n
        z0 = max(W / bw, H / bh)
        tem = len(rosto) > 0
        r = rosto[tempo.fonte] if tem else np.tile(np.float32([bw * .4, bh * .25, bw * .2, bh * .35] + [0] * 10), (n, 1))
        cx, cy, fh = r[:, 0] + r[:, 2] / 2, r[:, 1] + r[:, 3] / 2, r[:, 3]
        z, foco, tx = np.ones(n), np.stack([cx, cy], 1).astype(np.float64), np.full(n, np.nan)
        # parada: cada clipe fica no rosto médio; em pé a partir de vídeo deitado, segue devagar
        for k, c in enumerate(tempo.clipes):
            s = slice(c["n0"], c["n0"] + c["f1"] - c["f0"])
            m = s.stop - s.start
            if bw * z0 > W * 1.05:
                foco[s] = suave(foco[s], min(m, 61))
            else:
                foco[s] = np.median(foco[s], 0)
            z[s] = (1.0 if k % 2 == 0 else 1.065) * (1 + np.linspace(0, min(.05, .008 * m / 30), m))
        ativo = np.zeros(n, bool)
        for e in efeitos:
            t, s = e["tipo"], _dentro(n, e["n0"], e["n1"])
            m = s.stop - s.start
            if m <= 0:
                continue
            anda = np.linspace(0, 1, m)
            if t == "seguindo":
                seg = np.stack([cx, cy], 1)[s].astype(np.float64)
                foco[s] = suave(seg, min(m, 25))
                # rosto já grande no quadro: aproxima menos, para sobrar lugar para a legenda
                cabe = (.62 if W > H else .425) * H / max(1.0, float(np.median(fh[s])) * z0)
                z[s] = min(float(e.get("zoom", 1.35)), max(1.04, cabe)) * (1 + .03 * anda)
            elif E[t]["lugar"] == "lado":
                foco[s] = np.median(foco[s], 0) if not (bw * z0 > W * 1.05) else foco[s]
                z[s] = (1.1 if W > H else 1.0) * (1 + min(.04, .006 * m / 30) * anda)
                if W > H:
                    tx[s] = W * (.5 - .19 if e["lado"] == "direita" else .5 + .19)
            elif E[t]["lugar"] in ("pessoa", "fundo"):
                z[s] = 1 + min(.03, .005 * m / 30) * anda
                foco[s] = np.median(foco[s], 0) if not (bw * z0 > W * 1.05) else foco[s]
            else:
                continue
            ativo[s] = True
        # transições suaves dentro do clipe; na emenda o enquadramento pode mudar de uma vez
        if W > H:   # parada, a pessoa fica onde gravou; quanto mais perto, mais ela vai para o centro
            perto = np.clip((z - 1) / .3, 0, 1)
            base_tx = np.clip(z0 * foco[:, 0], .36 * W, .64 * W) * (1 - perto) + W / 2 * perto
        else:
            base_tx = np.full(n, W / 2)
        tx = np.where(np.isnan(tx), base_tx, tx)
        for c in tempo.clipes:
            s = slice(c["n0"], c["n0"] + c["f1"] - c["f0"])
            j = min(21, (s.stop - s.start) // 2 * 2 - 1)
            for v in (z, tx):
                v[s] = suave(v[s][:, None], j)[:, 0]
            foco[s] = suave(foco[s], j)
        Z = z0 * z
        # sem rosto cortado: sobra de cabelo em cima; ao afastar, a imagem volta ao natural
        ty = np.where(z > 1.12, H * (.42 if W > H else .4), Z * foco[:, 1] - (z - 1) * H * .35)
        ox = np.clip(tx - Z * foco[:, 0], W - Z * bw, 0)
        oy = np.clip(ty - Z * foco[:, 1], H - Z * bh, 0)
        topo = Z * (foco[:, 1] - 1.0 * fh) + oy
        oy = np.clip(np.where(topo < H * .03, oy + H * .03 - topo, oy), H - Z * bh, 0)
        self.z, self.ox, self.oy = Z, ox, oy
        self.rosto, self.tem_rosto = r, tem

    def matriz(self, n):
        return np.float32([[self.z[n], 0, self.ox[n]], [0, self.z[n], self.oy[n]]])

    def caixa(self, n, folga=.0):
        """Rosto com cabelo na tela: x0, y0, x1, y1."""
        x, y, w, h = self.rosto[n, :4]
        z, ox, oy = self.z[n], self.ox[n], self.oy[n]
        return (z * (x - folga * w) + ox, z * (y - (.32 + folga) * h) + oy, z * (x + w * (1 + folga)) + ox, z * (y + h * (1.04 + folga)) + oy)

    def area_rosto(self, a, b):
        """Região que o rosto ocupa durante o efeito inteiro."""
        q = np.array([self.caixa(n, .06) for n in range(max(0, a), min(self.n, b), 3)])
        return (np.percentile(q[:, 0], 3), np.percentile(q[:, 1], 3), np.percentile(q[:, 2], 97), np.percentile(q[:, 3], 97)) if len(q) else (0, 0, 0, 0)


def zona(cam, e, com_faixa: bool) -> dict:
    """Retângulo livre para um painel ao lado (deitado) ou embaixo do rosto (em pé)."""
    W, H = cam.W, cam.H
    x0, y0, x1, y1 = cam.area_rosto(e["n0"] + 10, e["n1"] - 6) if cam.tem_rosto else (W * .4, H * .2, W * .6, H * .6)
    if W > H:
        topo, base, m = 96, H - (240 if com_faixa else 96), 84
        if e["lado"] == "direita":
            a, b = x1 + 44, W - m
        else:
            a, b = m, x0 - 44
        larg = min(700, b - a)
        return {"x": round(b - larg if e["lado"] == "direita" else a), "y": topo, "w": round(larg), "h": base - topo}
    topo, base = max(y1 + 56, H * .5), H * (.69 if com_faixa else .8)   # abaixo disso ficam os botões dos aplicativos
    if base - topo < 380:   # rosto baixo ou muito perto: usa a parte de cima se ela for maior
        if y0 - 56 - H * .09 > base - topo:
            topo, base = H * .09, y0 - 56
    return {"x": 70, "y": round(topo), "w": W - 140, "h": round(base - topo)}


def escolher_lado(rosto, tempo, e, bw, anterior, maos=None):
    """O lado com mais espaço; com o rosto no meio, o lado em que a mão se mexe menos."""
    if e.get("lado") in ("direita", "esquerda"):
        return e["lado"]
    if not len(rosto):
        return "direita"
    s = tempo.fonte[max(0, e["n0"]):e["n1"]]
    c = float(np.median(rosto[s, 0] + rosto[s, 2] / 2)) / bw
    if maos is not None and len(maos) and len(s) and abs(c - .5) < .1:
        q = maos[(maos[:, 0] >= s.min()) & (maos[:, 0] <= s.max())]
        r = np.median(rosto[s], 0)
        q = q[q[:, 4::2].mean(1) < r[1] + 1.25 * r[3]]      # só as mãos na altura do painel; as que descansam embaixo não atrapalham
        x, m = q[:, 3::2].mean(1) / bw, max(1.0, float(s.max() - s.min()) / PASSO)
        esq, dire = float((x < .4).sum()) / m, float((x > .6).sum()) / m
        if abs(esq - dire) > .25:
            return "direita" if dire < esq else "esquerda"
    if abs(c - .5) > .035:
        return "direita" if c < .5 else "esquerda"
    return "esquerda" if anterior == "direita" else "direita"
