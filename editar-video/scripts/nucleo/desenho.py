"""Desenho sobre o vídeo: neon, textos, cartões e cenários. Tudo em BGR de 8 bits, para ser rápido sem placa de vídeo."""
import math
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .estilo import rgb

suave = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, x)))
expo = lambda x: 1 - 2 ** (-10 * min(1.0, max(0.0, x)))
volta = lambda x: 1 + 2.4 * (min(1.0, max(0.0, x)) - 1) ** 3 + 1.4 * (min(1.0, max(0.0, x)) - 1) ** 2
S16 = lambda p: np.round(np.asarray(p, np.float32) * 16).astype(np.int32)
P16 = lambda p: tuple(int(round(float(v) * 16)) for v in p)


def bgr(h, k=1.0):
    r, g, b = rgb(h)
    return (b * k, g * k, r * k)


# ---------- luz ----------
def somar(f, L):
    """Soma luz sem estourar um canal antes do outro: o azul continua azul e só o excesso vai para o branco. Altera f."""
    L = L.astype(np.float32, copy=False)
    m = cv2.max(cv2.max(L[..., 0], L[..., 1]), L[..., 2])
    iy, ix = np.nonzero(cv2.compare(m, 1.0, cv2.CMP_GT))     # só os pontos muito claros pedem a conta completa
    q, h, h1 = L[iy, ix], f[iy, ix].astype(np.float32), m[iy, ix][:, None]
    f[:] = cv2.add(f, cv2.multiply(255 - f, cv2.convertScaleAbs(L, alpha=255), scale=1 / 255))
    if len(iy):
        c = q / h1
        c += (1 - c) * (1 - 1 / h1) * .62
        f[iy, ix] = np.clip(255 - (255 - h) * (1 - .68 * c - .32 * np.minimum(q, 1)), 0, 255).astype(np.uint8)


def neon(f, g, halo=1.0, op=1.0):
    """g é um traço sobre preto. Entra em f com o traço nítido e um halo em volta."""
    if op <= .004:
        return f
    H, W = f.shape[:2]
    p = cv2.resize(g, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    x, y, w, h = cv2.boundingRect(cv2.max(cv2.max(p[..., 0], p[..., 1]), p[..., 2]))
    if not w:
        return f
    x0, y0, x1, y1 = max(0, x - 28), max(0, y - 28), min(W // 4, x + w + 28), min(H // 4, y + h + 28)
    q = p[y0:y1, x0:x1].astype(np.float32) / 255
    a = cv2.GaussianBlur(q, (0, 0), 3.2) * 1.5 + cv2.GaussianBlur(q, (0, 0), 9) * 1.3
    X0, Y0, X1, Y1 = x0 * 4, y0 * 4, W if x1 == W // 4 else x1 * 4, H if y1 == H // 4 else y1 * 4
    L = cv2.resize(a, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_LINEAR) * (halo * op) + g[Y0:Y1, X0:X1].astype(np.float32) * (op / 255)
    somar(f[Y0:Y1, X0:X1], L)
    return f


def linhas(g, P, pares, cor, esp):
    p, v = S16(np.nan_to_num(P)), ~np.isnan(P).any(1)
    cv2.polylines(g, [p[[a, b]] for a, b in pares if v[a] and v[b]], False, cor, esp, cv2.LINE_AA, 4)


def pontos(g, P, cor, r):
    for q in P:
        if not np.isnan(q[0]):
            cv2.circle(g, P16(q), int(r * 16), cor, -1, cv2.LINE_AA, 4)


def arco(g, cx, cy, r, a0, a1, cor, esp, achata=1.0):
    cv2.ellipse(g, P16((cx, cy)), (int(r * 16), int(r * achata * 16)), 0, a0, a1, cor, esp, cv2.LINE_AA, 4)


def cantos(g, x0, y0, x1, y1, L, cor, esp):
    for x, y, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        cv2.polylines(g, [S16([[x, y + sy * L], [x, y], [x + sx * L, y]])], False, cor, esp, cv2.LINE_AA, 4)


def escurecer(f, mapa, cor=None):
    """Multiplica o quadro por um mapa pequeno (0 a 1), ampliado com maciez."""
    H, W = f.shape[:2]
    m = cv2.resize((np.clip(mapa, 0, 1) * 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR)
    f = cv2.multiply(f, cv2.merge([m, m, m]), scale=1 / 255)
    if cor is None:
        return f
    m = 255 - m      # puxa a parte escura para a cor do estilo, em vez de cinza
    return cv2.add(f, cv2.merge([cv2.convertScaleAbs(m, alpha=v / 255) for v in cor]))


@lru_cache(8)
def grade(W, H, k=16):
    return tuple(np.meshgrid(np.arange(W // k + 1, dtype=np.float32) * k, np.arange(H // k + 1, dtype=np.float32) * k))


# ---------- texto e cartões ----------
@lru_cache(64)
def letra(arq, tam):
    return ImageFont.truetype(arq, tam)


def pronta(im: Image.Image) -> np.ndarray:
    """RGBA do Pillow -> BGRA já multiplicado pela transparência (cola sem borda escura)."""
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    a[..., :3] *= a[..., 3:] / 255
    return a[..., [2, 1, 0, 3]].round().astype(np.uint8)


def cabe(arq, txt, tam, larg):
    while tam > 16 and letra(arq, tam).getlength(txt) > larg:
        tam -= 2
    return tam


def colar(f, im, x, y, op=1.0, esc=1.0):
    """Cola um BGRA pronto com o canto em (x, y), aceitando fração de pixel e escala. Altera f."""
    if op <= .004 or esc <= .02:
        return
    H, W = f.shape[:2]
    if esc < .6:
        im = cv2.resize(im, None, fx=esc, fy=esc, interpolation=cv2.INTER_AREA)
        esc = 1.0
    ix, iy = math.floor(x), math.floor(y)
    w, h = math.ceil(im.shape[1] * esc) + 1, math.ceil(im.shape[0] * esc) + 1
    x0, y0, x1, y1 = max(0, ix), max(0, iy), min(W, ix + w), min(H, iy + h)
    if x1 <= x0 or y1 <= y0:
        return
    if x == ix and y == iy and esc == 1.0:
        q = im[y0 - iy:y1 - iy, x0 - ix:x1 - ix]
        y1, x1 = y0 + q.shape[0], x0 + q.shape[1]
    else:
        q = cv2.warpAffine(im, np.float32([[esc, 0, x - ix], [0, esc, y - iy]]), (w, h), flags=cv2.INTER_LINEAR)[y0 - iy:y1 - iy, x0 - ix:x1 - ix]
    r = f[y0:y1, x0:x1]
    a = cv2.merge([q[..., 3]] * 3)
    if op < 1:
        a, c = cv2.convertScaleAbs(a, alpha=op), cv2.convertScaleAbs(q[..., :3], alpha=op)
    else:
        c = q[..., :3]
    r[:] = cv2.add(cv2.multiply(r, 255 - a, scale=1 / 255), c)


def sobrepor(f, o):
    """Junta uma animação BGRA do tamanho da tela. Devolve a caixa ocupada (ou None)."""
    x, y, w, h = cv2.boundingRect(o[..., 3])
    if not w:
        return None
    r, q = f[y:y + h, x:x + w], o[y:y + h, x:x + w]
    a = cv2.merge([q[..., 3]] * 3)
    r[:] = cv2.add(cv2.multiply(r, 255 - a, scale=1 / 255), cv2.multiply(q[..., :3], a, scale=1 / 255))
    return x, y, w, h


@lru_cache(64)
def cartao(texto, valor, forte, media, cores, larg=430):
    """Etiqueta de vidro escuro com canto cortado."""
    C, s = dict(cores), 2
    tv = letra(forte, 92 * s) if valor else None
    tt = cabe(media, texto, 44 * s, (larg - 60) * s) if texto else 0
    wv = tv.getlength(valor) if valor else 0
    wt = letra(media, tt).getlength(texto) if texto else 0
    w = int(max(wv, wt) + 64 * s)
    h = int((28 + (92 if valor else 0) + (56 if texto else 0) + 14) * s)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d, c = ImageDraw.Draw(im), 18 * s
    P = [(0, 0), (w - c, 0), (w - 1, c), (w - 1, h - 1), (c, h - 1), (0, h - c)]
    d.polygon(P, fill=(*rgb(C["fundo2"]), 240))
    d.line(P + [P[0]], fill=(*rgb(C["linha"]), 190), width=2 * s, joint="curve")
    d.rectangle((0, 18 * s, 5 * s, h - 30 * s), fill=(*rgb(C["neon"]), 255))
    y = 12 * s
    if valor:
        d.text((32 * s, y), valor, font=tv, fill=(*rgb(C["neon"]), 255))
        y += 96 * s
    if texto:
        d.text((32 * s, y + 4 * s), texto, font=letra(media, tt), fill=(*rgb(C["texto"]), 255))
    return pronta(im.resize((w // s, h // s), Image.LANCZOS))


@lru_cache(32)
def bola(i, forte, cor):
    im = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((32, 32, 368, 368), fill=(*[int(v * .8) for v in rgb(cor)], 255))
    d.text((200, 194), str(i), font=letra(forte, 250), fill=(255, 255, 255, 255), anchor="mm")
    return pronta(im.resize((100, 100), Image.LANCZOS))


@lru_cache(8)
def palavra_gigante(txt, forte, larg, tam, cor):
    """Letras largas, com 40 px de folga em volta."""
    f = letra(forte, cabe(forte, txt, tam, larg))
    x0, y0, x1, y1 = f.getbbox(txt)
    im = Image.new("RGBA", (int(x1 - x0) + 80, int(y1 - y0) + 80), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((40 - x0, 40 - y0), txt, font=f, fill=(*rgb(cor), 255))
    return pronta(im)


# ---------- cenário ----------
class Cenario:
    """Fundo escuro na cor da pessoa, com chão em perspectiva e luz que passeia."""

    def __init__(self, W, H, cores):
        self.W, self.H, self.C = W, H, cores
        x, y = grade(W, H, 8)
        d = np.sqrt(((x - W / 2) / (W * .72)) ** 2 + ((y - H * .42) / (H * .8)) ** 2)[..., None]
        a, b, c = (np.float32(bgr(cores[k])) for k in ("fundo2", "vidro", "fundo"))
        g = np.where(d < .5, a + (b - a) * d * 2, b + (c - b) * np.clip((d - .5) * 2, 0, 1))
        self.base = cv2.resize(g.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        r = np.random.default_rng(7)   # pontilhado leve: evita faixas no degradê
        self.base = np.clip(self.base + r.random((H, W, 1), np.float32) * 1.6 - .3, 0, 255).astype(np.uint8)
        self.po = r.random((44, 4))

    def quadro(self, t):
        W, H, C, g = self.W, self.H, self.C, np.zeros((self.H, self.W, 3), np.uint8)
        hz, cor = H * .7, bgr(C["linha"], .55)
        for k in range(13):
            z = ((k + t * .45) % 13 + .35) / 13
            y = hz + (H - hz) * z ** 2.1 * 1.05
            cv2.line(g, P16((0, y)), P16((W, y)), tuple(v * min(1, z * 1.5) for v in cor), 2, cv2.LINE_AA, 4)
        for i in range(-11, 12):
            cv2.line(g, P16((W / 2 + i * W * .045, hz + 6)), P16((W / 2 + i * W * .27, H)), tuple(v * .6 for v in cor), 2, cv2.LINE_AA, 4)
        for a, b, v, r in self.po:
            y = (b - t * (.006 + .014 * v)) % 1
            cv2.circle(g, P16((a * W, y * H)), int((1.2 + 2.2 * r) * 16), bgr(C["neon"], .25 + .5 * v), -1, cv2.LINE_AA, 4)
        f = cv2.add(self.base, g)
        return self.luz(f, t, .3)

    def luz(self, f, t, forca):
        """Dois clarões da cor principal que se movem devagar."""
        W, H = self.W, self.H
        x, y = grade(W, H)
        k = 0
        for cx, cy, r, a in ((.2 + .14 * math.sin(t * .23), .23 + .08 * math.cos(t * .31), .27, 1.0), (.81 + .11 * math.cos(t * .19), .39 + .15 * math.sin(t * .27), .31, .85)):
            k = k + a * np.exp(-((x - cx * W) ** 2 + (y - cy * H) ** 2) / (2 * (r * max(W, H) * .62) ** 2))
        m = (k[..., None] * np.float32(bgr(self.C["principal"])) * forca).astype(np.uint8)
        m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
        return cv2.add(f, cv2.multiply(255 - f, m, scale=1 / 255))   # clareia sem estourar


def caixa_macia(W, H, cx, cy, w, h, r):
    """Máscara (0 a 255) de um retângulo de cantos redondos com borda lisa."""
    m = np.zeros((H, W), np.uint8)
    x0, y0, x1, y1, r = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, min(r, w / 2, h / 2)
    a = np.linspace(0, math.pi / 2, 32)
    P = [(x1 - r + r * math.cos(k), y1 - r + r * math.sin(k)) for k in a] + [(x0 + r - r * math.sin(k), y1 - r + r * math.cos(k)) for k in a]
    P += [(x0 + r - r * math.cos(k), y0 + r - r * math.sin(k)) for k in a] + [(x1 - r + r * math.sin(k), y0 + r - r * math.cos(k)) for k in a]
    cv2.fillPoly(m, [S16(P)], 255, cv2.LINE_AA, 4)
    return m


def misturar(a, b, m):
    """a*m + b*(1-m), com m de 0 a 255."""
    k = m.astype(np.float32) / 255
    return cv2.blendLinear(a, b, k, 1 - k)
