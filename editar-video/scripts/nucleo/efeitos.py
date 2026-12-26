"""Efeitos presos à pessoa. Cada um pode mexer no fundo, na frente ou na tela inteira.

O contexto c traz: n (quadro final), lt (segundos desde o começo), dur, e (dados do plano), tr (ponto da gravação -> tela),
caixa (rosto com cabelo na tela), fw e fh (tamanho do rosto), marcos, mascara, cores, W, H, u (escala pelo tamanho da pessoa).
"""
import json
import math

import cv2
import numpy as np

from .desenho import (P16, S16, arco, bgr, bola, caixa_macia, cantos, cartao, colar, escurecer, expo, grade, letra, linhas, misturar, neon, palavra_gigante, pontos, pronta, somar, suave, volta)
from .marcos import CORPO, MAO

BRANCO = (255, 250, 244)
folha = lambda c: np.zeros((c.H, c.W, 3), np.uint8)
saida = lambda c, s=.2: 1.0 if c.e.get("fica") else suave((c.dur - c.lt) / s)
LIG = {}


def _lig(c):
    if not LIG:
        LIG.update(json.loads((c.proj / "medidas" / "ligacoes.json").read_text()))
    return LIG


def _escuro_fora(c, f, k, x0, y0, x1, y1, piso):
    """Escurece tudo menos uma elipse em volta da caixa."""
    x, y = grade(c.W, c.H)
    d = np.sqrt(((x - (x0 + x1) / 2) / max(1, (x1 - x0) * .74)) ** 2 + ((y - (y0 + y1) / 2) / max(1, (y1 - y0) * .72)) ** 2)
    return escurecer(f, 1 - k * (1 - piso) * np.clip((d - .7) / .9, 0, 1), bgr(c.cores["fundo"]))


# ---------- rosto ----------
def rosto(f, c):
    x0, y0, x1, y1 = c.caixa
    k, acha = suave(c.lt / .4) * saida(c), .3
    f, g, o = _escuro_fora(c, f, k, x0, y0, x1, y1, .42), folha(c), expo((c.lt - acha) / .5)
    if c.lt < acha + .12:
        y = c.H * (.1 + .8 * (.5 - .5 * math.cos(c.lt / acha * math.pi)))
        cv2.line(g, (int(c.W * .06), int(y)), (int(c.W * .94), int(y)), c.neon, 4, cv2.LINE_AA)
    if o > 0:
        r = 130 * (1 - o) + 3 * math.sin(c.lt * 2.4)
        cantos(g, x0 - 46 * c.u - r, y0 - 28 * c.u - r, x1 + 46 * c.u + r, y1 + 34 * c.u + r, 78 * c.u, c.neon, max(3, round(6 * c.u)))
        for i, p in enumerate(c.tr(c.rosto[4:14].reshape(5, 2))):
            s = volta((c.lt - acha - .2 - i * .07) / .3) if c.lt > acha + .2 + i * .07 else 0
            if s > 0:
                pontos(g, [p], BRANCO, 6 * s * c.u)
                cv2.circle(g, P16(p), int((15 + 3 * math.sin(c.lt * 6 + i)) * s * c.u * 16), c.neon, 3, cv2.LINE_AA, 4)
    return neon(f, g, op=saida(c))


# ---------- pontos e malha ----------
def _rede(c, f, face, maos, corpo, completa):
    g, fina, op = folha(c), folha(c), saida(c)
    R = c.m.rosto(c.n) if face else None
    if R is not None:
        p, L = c.tr(R), _lig(c)
        y0, y1 = p[:, 1].min(), p[:, 1].max()
        lim = y0 - 20 + (y1 - y0 + 60) * suave(c.lt / .7)   # a rede desce pelo rosto
        v = p[:, 1] < lim
        linhas(g, p, [e for e in L["contorno"] if v[e[0]] and v[e[1]]], c.neon, 2)
        if completa:
            linhas(fina, p, [e for e in L["rede"] if v[e[0]] and v[e[1]]], c.neon, 1)
        pontos(g, p[v][::3 if completa else 6], BRANCO, 1.7)
        if c.lt < .8:
            cv2.line(g, (int(p[:, 0].min() - 50), int(lim)), (int(p[:, 0].max() + 50), int(lim)), BRANCO, 3, cv2.LINE_AA)
    if corpo:
        p, e = c.tr(c.m.corpo(c.n)), suave((c.lt - .5) / .4)
        cor = tuple(v * e for v in c.neon)
        linhas(g, p, CORPO, cor, 5)
        pontos(g, p[[11, 12, 13, 14, 15, 16, 23, 24]], tuple(v * e for v in BRANCO), 9 * c.u)
    if maos:
        e = suave((c.lt - .2) / .3)
        for m in (0, 1):
            h = c.m.mao(m, c.n)
            if h is not None:
                p = c.tr(h)
                linhas(g, p, MAO, tuple(v * e for v in c.neon), 4)
                pontos(g, p, tuple(v * e for v in BRANCO), 6 * c.u)
    f = escurecer(f, np.full((2, 2), 1 - .36 * suave(c.lt / .4) * op, np.float32))
    if completa:
        somar(f, fina.astype(np.float32) * (.42 * op / 255))
    return neon(f, g, op=op)


def pontos_luz(f, c):
    a = c.e.get("alvo", "tudo")
    return _rede(c, f, a != "maos", a != "rosto", False, False)


def malha(f, c):
    return _rede(c, f, True, True, True, True)


# ---------- objeto na mão ----------
def _cubo(L, t, cores):
    """Cubo de vidro girando, desenhado em dobro e reduzido."""
    s, n = 2, int(L * 1.9)
    im = np.zeros((n * s, n * s, 4), np.uint8)
    a, b, V = t * 1.1, .5 + .12 * math.sin(t * .9), np.float32([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
    Ry = np.float32([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    Rx = np.float32([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    P = V @ Ry.T @ Rx.T
    Q = P[:, :2] * (4.6 / (4.6 + P[:, 2:])) * L * s * .36 + n * s / 2
    claro, medio, fundo = (np.float32(bgr(cores[k])) for k in ("neon", "vivo", "fundo2"))
    for F in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
        q = P[list(F)]
        nm = q.mean(0)
        if nm[2] > -.05:      # face de trás
            continue
        z = float(np.clip(.25 + .55 * -nm[2] - .45 * nm[1], 0, 1))
        cor = fundo + (medio - fundo) * z + (claro - medio) * max(0, z - .62) * .8
        cv2.fillConvexPoly(im, S16(Q[list(F)]), (*[float(v) for v in cor], 255), cv2.LINE_AA, 4)
        cv2.polylines(im, [S16(Q[list(F)])], True, (*[float(v) for v in claro], 255), 5, cv2.LINE_AA, 4)
        m = Q[list(F)].mean(0)
        cv2.polylines(im, [S16(m + (Q[list(F)] - m) * .5)], True, (*[float(v) for v in claro * .8], 255), 3, cv2.LINE_AA, 4)
    return cv2.resize(im, (n, n), interpolation=cv2.INTER_AREA)


_img = {}


def _figura(p, lado):
    """Imagem da pessoa: recorta a borda transparente; foto comum vira um cartão."""
    if (p, lado) not in _img:
        from PIL import Image, ImageDraw, ImageOps
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGBA")
        if im.getextrema()[3][0] < 250:
            im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox())
        else:
            m = Image.new("L", im.size, 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), int(min(im.size) * .09), fill=255)
            im.putalpha(m)
        im.thumbnail((lado, lado), Image.LANCZOS)
        _img[p, lado] = pronta(im)
    return _img[p, lado]


PALMA = [5, 9, 13, 17]


def _onde(c, n):
    """Centro do objeto na gravação e fase do salto."""
    a = {"esquerda": 0, "direita": 1}[c.e["mao"]]
    if "troca_n" not in c.e:
        return c.m.ponto(a, n, PALMA, 4), None
    if "_pouso" not in c.e:
        s0 = c.e["troca_n"]
        c.e["_pouso"] = next((k for k in range(s0 + 24, s0 + 55) if c.m.ponto(1 - a, k, PALMA, 4) is not None), 0)
        c.e["_de"] = next((k for k in range(s0, s0 - 20, -1) if c.m.ponto(a, k, PALMA, 4) is not None), s0)
    s0, s1 = c.e["_de"], c.e["_pouso"]
    if not s1 or n <= s0:
        return c.m.ponto(a, n, PALMA, 4), None
    if n >= s1:
        return c.m.ponto(1 - a, n, PALMA, 4), None
    A, B, u = c.m.ponto(a, s0, PALMA, 4), c.m.ponto(1 - a, s1, PALMA, 4), (n - s0) / (s1 - s0)
    if A is None or B is None:
        return None, None
    alto = c.rosto[1] - .55 * c.rosto[3]          # o arco passa acima da cabeça
    alto = max(alto, c.topo_visivel + .5 * c.rosto[3])
    meio = (A[1] + B[1]) / 2
    return np.float32([A[0] * (1 - u) + B[0] * u, A[1] * (1 - u) + B[1] * u - 4 * u * (1 - u) * max(0, meio - alto)]), u


def _ao_lado(c, x, y, L):
    """Tira o objeto da frente do rosto, para o lado mais perto."""
    x0, y0, x1, y1 = c.caixa
    if x0 - L * .5 < x < x1 + L * .5 and y0 - L * .5 < y < y1 + L * .4:
        x = x0 - L * .56 if x < (x0 + x1) / 2 else x1 + L * .56
    return float(np.clip(x, L * .55, c.W - L * .55)), y


def _salto(c, u, L):
    """Caminho entre as mãos, na tela: sobe ao lado do rosto, passa por cima da cabeça (menor, se faltar espaço) e desce do outro lado."""
    a = {"esquerda": 0, "direita": 1}[c.e["mao"]]
    A, B = (_ao_lado(c, *(c.tr(c.m.ponto(m, n, PALMA, 4)) - [0, L * .5 - 12]), L) for m, n in ((a, c.e["_de"]), (1 - a, c.e["_pouso"])))
    v = math.pi * suave(u)
    y0, sobe = c.caixa[1], max(0, math.sin(v)) ** .55      # um arco de ombros largos, para a ida e a volta não tocarem no rosto
    s = float(np.clip((y0 - 20) / (1.1 * L), .42, 1))
    topo, anda = max(y0 - L * s * .55 - 4, L * s * .55 + 8), .5 - .5 * math.cos(v)
    return A[0] + (B[0] - A[0]) * anda, (A[1] + (B[1] - A[1]) * anda) * (1 - sobe) + topo * sobe, 1 - (1 - s) * sobe


def objeto(f, c):
    P, u = _onde(c, c.n)
    if P is None:      # a mão sumiu por um instante: o objeto espera onde estava
        for d in range(1, 13):
            P, u = _onde(c, c.n - d)
            if P is not None:
                break
    if P is None:
        return f
    if "_tam" not in c.e:
        T = [np.linalg.norm(h[9] - h[0]) for k in range(c.e["n0"], c.e["n1"], 5) for m in (0, 1) if (h := c.m.mao(m, k)) is not None]
        c.e["_tam"] = float(np.median(T)) if T else c.fw_base * .5
    L = float(np.clip(1.75 * c.e["_tam"] * c.z, 110 * c.k, 300 * c.k))
    if u is None:
        x, y = c.tr(P)
        x, y = _ao_lado(c, x, float(np.clip(y - L * .5 + 12, L * .55 + 12, c.H - L * .5)), L)
        menor = 1
    else:
        x, y, menor = _salto(c, u, L)
    op, cresce, g = saida(c, .15), volta(c.lt / .4) * menor, folha(c)
    if u is None:      # anéis de luz na palma
        by, k = y + L * .52, (c.lt * 1.1) % 1
        cv2.ellipse(g, P16((x, by)), (int(L * (.34 + .34 * k) * 16), int(L * (.08 + .09 * k) * 16)), 0, 0, 360, tuple(v * (1 - k) for v in c.neon), 4, cv2.LINE_AA, 4)
        cv2.ellipse(g, P16((x, by)), (int(L * .44 * 16), int(L * .1 * 16)), 0, 0, 360, c.neon, 3, cv2.LINE_AA, 4)
        gira = 4 * math.sin(c.lt * 3)
        y -= 6 + 5 * math.sin(c.lt * 5)
    else:
        ant = None
        for i in range(22):
            q, w = _onde(c, c.n - 21 + i)
            if q is None or w is None:
                ant = None
                continue
            q = _salto(c, w, L)[:2]
            if ant is not None:
                s = (i + 1) / 22
                cv2.line(g, P16(ant), P16(q), tuple(v * s * .9 for v in c.neon), max(1, int(24 * s * c.k)), cv2.LINE_AA, 4)
            ant = q
        gira = 360 * suave(u) * (1 if c.e["mao"] == "direita" else -1)
    f = neon(f, g, op=op)
    if c.e.get("imagem"):
        im = _figura(c.e["imagem"], 512)
        h, w = im.shape[:2]
        n, k = int(math.hypot(w, h)) + 4, L * 1.1 / max(w, h) * cresce
        M = cv2.getRotationMatrix2D((w / 2, h / 2), gira, 1)
        M[:, 2] += n / 2 - np.float32([w / 2, h / 2])
        im = cv2.warpAffine(im, M, (n, n), flags=cv2.INTER_LINEAR)
        colar(f, im, x - n * k / 2, y - n * k / 2, op, k)
    else:
        im = _cubo(L, c.lt + (u or 0) * 3, c.cores)
        colar(f, im, x - im.shape[1] * cresce / 2, y - im.shape[0] * cresce / 2, op, cresce)
    L *= menor
    c.marcar(x - L / 2, y - L / 2, x + L / 2, y + L / 2, rosto=u is None)
    return f


# ---------- desenho no ar ----------
def traco(f, c):
    vida, m = 1.9, {"esquerda": 0, "direita": 1}[c.e["mao"]]
    P, I = [], []
    for n in range(max(c.e["n0"], c.n - int(vida * 30)), c.n + 1):
        p = c.m.ponto(m, n, [8], 2)
        if p is not None:
            P.append(p)
            I.append((c.n - n) / 30)
    if not P:
        return f
    g, nu, op = folha(c), folha(c), saida(c)
    P = np.float32(P)
    if len(P) > 4:
        s, u = np.arange(len(P)), np.linspace(0, len(P) - 1, len(P) * 6)
        Q, w = np.stack([np.interp(u, s, P[:, i]) for i in (0, 1)], 1), np.hanning(17)[1:-1]
        Q = np.stack([np.convolve(np.pad(Q[:, i], 7, "edge"), w / w.sum(), "valid") for i in (0, 1)], 1)
        idade, Q = np.interp(u, s, I), c.tr(Q)
        for a, b, i in zip(Q, Q[1:], idade[1:]):
            r = 1 - i / vida
            if r > 0:
                k = r ** .8
                cv2.line(g, P16(a), P16(b), tuple(v * k for v in c.neon), max(1, round((3 + 15 * r) * c.u)), cv2.LINE_AA, 4)
                cv2.line(nu, P16(a), P16(b), tuple(v * k for v in BRANCO), max(1, round((1 + 6 * r) * c.u)), cv2.LINE_AA, 4)
    if I[-1] == 0:
        x, s = c.tr(P[-1]), 1 + .15 * math.sin(c.lt * 9)
        pontos(nu, [x], BRANCO, 10 * s * c.u)
        cv2.circle(g, P16(x), int(26 * s * c.u * 16), c.neon, 4, cv2.LINE_AA, 4)
    f = escurecer(f, np.full((2, 2), 1 - .2 * suave(c.lt / .4) * op, np.float32))
    neon(f, g, 1.15, op)
    return neon(f, nu, 0, op)


# ---------- números nos dedos ----------
def dedos(f, c):
    m, op, g, it = {"esquerda": 0, "direita": 1}[c.e["mao"]], saida(c, .25), folha(c), []
    h = c.m.mao(m, c.n)
    if h is None:
        return f
    g2, p = folha(c), c.tr(h)
    pts = p[[4, 8, 12, 16, 20]]      # some junto quando a mão sai da tela
    dentro = ((pts > 12) & (pts < [c.W - 12, c.H - 12])).all(1).mean()
    op *= suave((dentro - .35) / .45)
    if op <= .01:
        return f
    linhas(g2, p, MAO, tuple(v * .75 for v in c.neon), 3)
    pontos(g2, p, BRANCO, 5 * c.u)
    f = neon(f, g2, .8, op * suave(c.lt / .3))
    R = 43 * max(.8, c.u)
    for i, (dedo, on) in enumerate(zip(c.e["dedos_lista"], c.e["subidas"])):
        lt = (c.n - on) / 30
        if lt < 0:
            continue
        tip, base = ((4, 3), (8, 6), (12, 10), (16, 14), (20, 18))[dedo]
        a, b = c.m.ponto(m, c.n, [tip], 2), c.m.ponto(m, c.n, [base], 2)
        if a is None or b is None:
            continue
        a, b = c.tr(a), c.tr(b)
        d = (a - b) / (np.hypot(*(a - b)) + 1e-3)
        if tip == 4:
            d = np.float32([.8 if a[0] > b[0] else -.8, -.6])
        e = volta(lt / .35)
        it.append([i, a + d * (24 + 56 * e) * max(.8, c.u), R * e, a, lt])
    for _ in range(5):      # as bolinhas não se encostam nem saem da tela
        for i, A in enumerate(it):
            for B in it[i + 1:]:
                v = B[1] - A[1]
                L = np.hypot(*v) + 1e-3
                falta = max(0, R * 2.3 - L) / 2
                A[1], B[1] = A[1] - v / L * falta, B[1] + v / L * falta
        for x in it:
            x[1] = np.clip(x[1], R * 1.4, [c.W - R * 1.4, c.H - R * 1.4])
    for i, o, r, a, lt in it:
        cv2.line(g, P16(a), P16(o), c.neon, 3, cv2.LINE_AA, 4)
        cv2.circle(g, P16(o), int(r * 16), c.neon, 5, cv2.LINE_AA, 4)
        if lt < .5:
            cv2.circle(g, P16(o), int((r + 90 * lt) * 16), tuple(v * (1 - lt * 2) for v in BRANCO), 3, cv2.LINE_AA, 4)
    f = neon(f, g, op=op)
    for i, o, r, a, lt in it:
        k = r / 43
        colar(f, bola(i + 1, c.fontes["forte"], c.cores["principal"]), o[0] - 50 * k, o[1] - 50 * k, op, k)
        c.marcar(o[0] - r, o[1] - r, o[0] + r, o[1] + r)
    return f


# ---------- painéis presos ----------
def presos(f, c):
    g, op, colas = folha(c), saida(c), []
    x0, y0, x1, y1 = c.caixa
    usados = []
    for i, it in enumerate(c.e["itens"]):
        e = expo((c.lt - it["t"] + .1) / .6)
        if e <= 0:
            continue
        dir_pessoa = it["onde"].endswith("direito") or it["onde"].endswith("direita")
        if it["onde"].startswith("ombro"):
            P = c.m.corpo(c.n)[12 if dir_pessoa else 11]
            P = None if np.isnan(P[0]) else P
        else:
            P = c.m.ponto(1 if dir_pessoa else 0, c.n, PALMA, 4)
        if P is None:
            continue
        p, im = c.tr(P), cartao(it.get("texto") or "", str(it.get("valor") or ""), c.fontes["forte"], c.fontes["media"], tuple(c.cores.items()))
        h, w = im.shape[:2]
        k = min(1.0, (c.W * .44) / w) * c.k * (.6 + .4 * e)
        w, h, s = w * k, h * k, 1 if p[0] > (x0 + x1) / 2 else -1
        if it["onde"].startswith("ombro"):
            x, y = p[0] + s * (w / 2 + 46 * c.k), p[1] - h * .5 - 90 * c.k
            livre = max(0, (c.W - x1) if s > 0 else x0)
            if livre < w + 40:      # sem espaço ao lado do rosto: desce para o peito
                y = max(y, y1 + h / 2 + 34)
        else:
            x, y = p[0], p[1] - h / 2 - 120 * c.k
            if x0 - 24 < x + w / 2 and x - w / 2 < x1 + 24 and y - h / 2 < y1 + 20:
                x = x0 - w / 2 - 30 if s < 0 else x1 + w / 2 + 30
        x, y = float(np.clip(x, w / 2 + 28, c.W - w / 2 - 28)), float(np.clip(y, h / 2 + 28, c.H - h / 2 - 28))
        if x - w / 2 < x1 + 16 and x + w / 2 > x0 - 16 and y - h / 2 < y1 + 16 and y + h / 2 > y0:
            y = min(c.H - h / 2 - 28, y1 + h / 2 + 34)
        for q in usados:
            if abs(q[0] - x) < (q[2] + w) / 2 + 16 and abs(q[1] - y) < (q[3] + h) / 2 + 16:
                y = min(c.H - h / 2 - 28, q[1] + (q[3] + h) / 2 + 20)
        usados.append((x, y, w, h))
        y += 7 * math.sin(c.lt * 1.6 + i)
        b = np.float32([x - s * w / 2 if abs(p[0] - x) > w / 2 else x, y if abs(p[0] - x) > w / 2 else y + h / 2])
        meio = np.float32([p[0] + (b[0] - p[0]) * .45, p[1]])
        cv2.polylines(g, [S16([p, p + (meio - p) * e, p + (b - p) * e])], False, c.neon, 3, cv2.LINE_AA, 4)
        pontos(g, [p], BRANCO, 8 * c.k)
        cv2.circle(g, P16(p), int((18 + 4 * math.sin(c.lt * 4 + i)) * c.k * 16), c.neon, 3, cv2.LINE_AA, 4)
        colas.append((im, x, y, w, h, k, e))
    f = neon(f, g, op=op)
    for im, x, y, w, h, k, e in colas:
        colar(f, im, x - w / 2, y - h / 2, op * min(1, e * 1.5), k)
        c.marcar(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    return f


# ---------- com recorte da pessoa ----------
def foco_fundo(b, c):
    k = suave(c.lt / .4) * saida(c)
    cinza = cv2.cvtColor(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    b = cv2.addWeighted(b, 1 - .5 * k, cinza, .5 * k, 0)
    b = cv2.convertScaleAbs(b, alpha=1 - .74 * k)
    return cv2.add(b, np.full_like(b, [round(v * .7 * k) for v in bgr(c.cores["fundo2"])]))      # puxa para a cor do estilo, em vez de cinza


def aneis_fundo(b, c):
    x0, y0, x1, y1 = c.caixa
    cx, cy, r0 = (x0 + x1) / 2, y0 + (y1 - y0) * .55, max(x1 - x0, (y1 - y0) * .8)
    g, op, e, t = folha(c), saida(c, .3), volta(c.lt / .7), c.lt
    for r, w, cor, esp, arcos in ((.95, 34, c.neon, 7, ((0, 150), (200, 90))), (1.22, -22, c.vivo, 13, ((30, 120), (190, 130))), (1.5, 15, c.neon, 4, ((0, 80), (120, 80), (240, 80))), (1.84, -10, c.vivo, 6, ((60, 200),)), (2.2, 7, c.neon, 3, ((10, 110), (170, 140)))):
        R = r0 * r * e * (1 + .015 * math.sin(t * 1.7 + r * 5))
        for a, l in arcos:
            arco(g, cx, cy, R, a + w * t, a + w * t + l, cor, max(2, round(esp * c.k)))
    a = math.radians(-70 + 46 * t)
    pontos(g, [(cx + r0 * 1.5 * e * math.cos(a), cy + r0 * 1.5 * e * math.sin(a))], bgr(c.cores["destaque"]), 10 * c.k)
    for i in range(18):      # pontos de luz na órbita, nunca raios
        a = math.radians(i * 20 - 13 * t)
        pontos(g, [(cx + r0 * 2.02 * e * math.cos(a), cy + r0 * 2.02 * e * math.sin(a))], c.neon, 3.2 * c.k)
    b = cv2.convertScaleAbs(b, alpha=1 - .25 * op * suave(c.lt / .4))
    return neon(b, g, 1.2, op)


def _letreiro(c):
    """Onde a palavra gigante fica. Escolhido uma vez por efeito, com a posição média da cabeça.

    Com espaço em cima, a palavra passa por trás do cabelo. Sem espaço, ela se abre em volta da cabeça:
    nenhuma letra some, e as duas do meio ficam um pouco atrás da pessoa.
    """
    if "_letras" in c.e:
        return c.e["_letras"]
    T, W, H = " ".join(c.e["texto"].upper().split()), c.W, c.H
    q = np.float32([c.caixa_em(n) for n in range(c.e["n0"], c.e["n1"], 6)])
    x0, y0, x1, y1 = np.median(q, 0)
    im = palavra_gigante(T, c.fontes["forte"], int(W * .93), int(H * (.46 if W > H else .2)), c.cores["texto"])
    h, w = im.shape[0] - 80, im.shape[1] - 80
    if y0 > h * .62 + H * .02 or w < (x1 - x0) * 1.15:
        y = max(H * .02, y0 + h * .32 - h) - 40
        c.e["_letras"] = [(im, (W - w) / 2 - 40, y)]
        return c.e["_letras"]
    meio = [i for i, l in enumerate(T) if l == " "]
    f, total = letra(c.fontes["forte"], 200), None
    total = f.getlength(T)
    cortes = [(i, i + 1) for i in meio] if meio else [(i, i) for i in range(1, len(T))]
    i, j = min(cortes, key=lambda k: abs(f.getlength(T[:k[0]]) - total / 2) + (0 if meio else .01 * k[0]))
    cobre = (x1 - x0) * .13
    esp, dir_ = x0 + cobre - W * .03, W * .97 - x1 + cobre
    tam = min(esp / max(1, f.getlength(T[:i])), dir_ / max(1, f.getlength(T[j:]))) * 200
    tam = int(min(tam, H * .46))
    out = []
    for t, lado in ((T[:i], 0), (T[j:], 1)):
        im = palavra_gigante(t, c.fontes["forte"], W, tam, c.cores["texto"])
        w = im.shape[1] - 80
        out.append((im, (x0 + cobre - w if lado == 0 else x1 - cobre) - 40, max(H * .03, (y0 + y1) / 2 - (im.shape[0] - 80) * .62) - 40))
    y = max(k[2] for k in out)
    base = max(k[2] + k[0].shape[0] for k in out)      # alinhadas pela base das letras
    c.e["_letras"] = [(im, x, base - im.shape[0]) for im, x, _ in out]
    return c.e["_letras"]


def atras_fundo(b, c):
    e, op = expo(c.lt / .55), saida(c, .25)
    k = (1.1 - .1 * e) * (1 + .022 * c.lt / max(c.dur, 1))
    b = cv2.convertScaleAbs(b, alpha=1 - .35 * op * suave(c.lt / .3))
    g, m = np.zeros_like(b), 10 * math.sin(c.lt * .8)
    pos = [(im, c.W / 2 + (x + im.shape[1] / 2 - c.W / 2) * k - im.shape[1] * k / 2 + m, y - im.shape[0] * (k - 1) / 2 + 60 * (1 - e)) for im, x, y in _letreiro(c)]
    for im, x, y in pos:
        colar(g, im, x, y, 1, k)
    p = cv2.GaussianBlur(cv2.resize(g, (c.W // 4, c.H // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), 9)
    somar(b, cv2.resize(p, (c.W, c.H)) * (np.float32(c.vivo) / 255 * 1.1 * op * e))
    for im, x, y in pos:
        colar(b, im, x, y, op * min(1, e * 1.3), k)
    return b


def contorno_fundo(b, c):
    p = c.lt / 1.2
    if c.e.get("imagem"):
        if "_fundo" not in c.e:
            c.e["_fundo"] = _cobrir(c.e["imagem"], int(c.W * 1.08), int(c.H * 1.08))
        z = c.lt / max(c.dur, 1)
        nv = cv2.warpAffine(c.e["_fundo"], np.float32([[1, 0, -c.W * .08 * z], [0, 1, -c.H * .04]]), (c.W, c.H), flags=cv2.INTER_LINEAR)
        nv = cv2.convertScaleAbs(nv, alpha=.62)
    else:
        nv = c.cenario.quadro(c.n / 30)
    if p >= 1.3:
        return nv
    gx, gy = max(8, c.W // 48), max(8, c.H // 48)
    r = np.random.default_rng(3).random((gy, gx), np.float32)
    k = (p * 1.1 - r * .5 - (1 - np.linspace(0, 1, gx, dtype=np.float32))[None] * .5) * 8
    m = cv2.resize(np.clip(k, 0, 1), (c.W, c.H), interpolation=cv2.INTER_NEAREST)
    borda = np.clip(k, 0, 1) * (1 - np.clip(k - 1.2, 0, 1))
    f = cv2.blendLinear(nv, b, m, 1 - m)
    somar(f, cv2.resize(borda, (c.W, c.H), interpolation=cv2.INTER_NEAREST)[..., None] * (np.float32(c.vivo) / 255 * .45))
    return f


def contorno(f, c):
    """Linha neon em volta da silhueta, desenhada no sentido do relógio."""
    p = suave((c.lt - .35) / 1.4)
    if p <= 0 or c.mascara is None:
        return f
    a = cv2.resize(c.mascara, (c.W // 2, c.H // 2), interpolation=cv2.INTER_AREA)
    d = cv2.subtract(cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))), a).astype(np.float32) / 255
    x0, y0, x1, y1 = c.caixa
    if p < 1:
        x, y = grade(c.W, c.H, 8)
        v = (np.arctan2(x - (x0 + x1) / 2, -(y - (y0 + y1) / 2 - (y1 - y0) * .5)) + math.pi) / (2 * math.pi)
        d *= cv2.resize(np.clip((p * 1.04 - v) * 60, 0, 1).astype(np.float32), (c.W // 2, c.H // 2))
    g = cv2.resize(np.clip(d * 1.5, 0, 1), (c.W, c.H), interpolation=cv2.INTER_LINEAR)
    g = np.clip(g[..., None] * np.float32(c.neon), 0, 255).astype(np.uint8)
    return neon(f, g, 1.1, (.86 + .14 * math.sin(c.lt * 3)) * saida(c))


# ---------- tela inteira ----------
def celular(f, c):
    """O vídeo deitado encolhe e vira a tela de um celular, com a pessoa sempre no centro."""
    W, H, t = c.W, c.H, c.lt
    a, b = suave(t / .8), suave((t - c.dur * .38) / .9)
    x0, y0, x1, y1 = c.caixa
    fx, fy = (x0 + x1) / 2, (y0 + y1) / 2
    ch = H * .84
    w, h = W * (1.03 - .38 * a), H * (1.04 - .4 * a)
    w, h, z = w + (ch * 9 / 16 - w) * b, h + (ch - h) * b, (1.03 - .38 * a) * (1 - b) + ch / H * 1.05 * b
    px = W / 2 + (np.clip(fx, w / z / 2, W - w / z / 2) - W / 2) * b
    py = H / 2
    cx, cy, r = W / 2, H / 2 + 8 * math.sin(t * 1.1) * b, 8 + 44 * b
    fundo = c.cenario.quadro(c.n / 30)
    v = cv2.warpAffine(f, np.float32([[z, 0, cx - z * px], [0, z, cy - z * py]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if b > .02:      # corpo do aparelho
        g = np.zeros((H, W, 3), np.uint8)
        P = caixa_macia(W, H, cx, cy, w + 40, h + 40, r + 18)
        g[P > 0] = c.vivo
        g = cv2.multiply(g, cv2.merge([P] * 3), scale=1 / 255)
        som = cv2.GaussianBlur(cv2.resize(g, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), 14)
        somar(fundo, cv2.resize(som, (W, H)) * .7 * b)
        for m, cor in ((P, c.neon), (caixa_macia(W, H, cx, cy, w + 34, h + 34, r + 15), (24, 13, 8))):
            fundo = misturar(np.full_like(fundo, cor), fundo, cv2.convertScaleAbs(m, alpha=b))
    f = misturar(v, fundo, caixa_macia(W, H, cx, cy, w, h, r))
    if a * (1 - b) > .02:
        g = np.zeros_like(f)
        cv2.rectangle(g, P16((cx - w / 2, cy - h / 2)), P16((cx + w / 2, cy + h / 2)), c.neon, 3, cv2.LINE_AA, 4)
        f = neon(f, g, .8, a * (1 - b))
    if b > .5:
        cv2.line(f, P16((cx - 34, cy - h / 2 + 26)), P16((cx + 34, cy - h / 2 + 26)), (24, 13, 8), 16, cv2.LINE_AA, 4)
    c.caixa = (cx + z * (x0 - px), cy + z * (y0 - py), cx + z * (x1 - px), cy + z * (y1 - py))
    return f


def _cobrir(p, W, H):
    """Abre a imagem (com a rotação da câmera) e preenche a tela sem esticar."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    a = np.asarray(im)[..., ::-1]
    h, w = a.shape[:2]
    k = max(W / w, H / h)
    interp = cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC
    if k * min(w / W, h / H) > 1.0 and max(w * k / W, h * k / H) > 1.75:      # foto em pé num vídeo deitado: mostra inteira
        b = cv2.resize(a, (int(w * k), int(h * k)), interpolation=interp)
        y, x = (b.shape[0] - H) // 2, (b.shape[1] - W) // 2
        fundo = cv2.convertScaleAbs(cv2.GaussianBlur(b[y:y + H, x:x + W], (0, 0), 38), alpha=.42)
        q = min(W / w, H / h) * .94
        s = cv2.resize(a, (int(w * q), int(h * q)), interpolation=cv2.INTER_AREA if q < 1 else cv2.INTER_CUBIC)
        y, x = (H - s.shape[0]) // 2, (W - s.shape[1]) // 2
        fundo[y:y + s.shape[0], x:x + s.shape[1]] = s
        return fundo
    b = cv2.resize(a, (max(W, round(w * k)), max(H, round(h * k))), interpolation=interp)
    y, x = (b.shape[0] - H) // 2, (b.shape[1] - W) // 2
    return b[y:y + H, x:x + W].copy()


def foto(f, c):
    """A câmera anda dentro da foto. Com a profundidade medida, o que está perto se move mais."""
    W, H, e = c.W, c.H, c.e
    if "_foto" not in e:
        e["_foto"] = _cobrir(e["imagem"], int(W * 1.12), int(H * 1.12))
        p = c.proj / "medidas" / f"prof_{c.marca_foto}.npy"
        e["_prof"] = np.load(p) if p.exists() else None
        x, y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
        e["_xy"] = x - W / 2, y - H / 2
    im, q = e["_foto"], c.lt / max(c.dur, 1e-3)
    A, L = im.shape[:2]
    z = 1.0 + .07 * suave(q)
    if e["_prof"] is None:
        k = 1.02 + .08 * q
        f = cv2.warpAffine(im, np.float32([[k, 0, W / 2 - k * L / 2 + W * .03 * (.5 - q)], [0, k, H / 2 - k * A / 2]]), (W, H), flags=cv2.INTER_LINEAR)
    else:
        X, Y = e["_xy"]
        dx, dy, av = W * .034 * math.sin((q - .5) * 2.4), H * .014 * math.cos(q * 3.1), .02 + .085 * q
        sx, sy = X / z + L / 2, Y / z + A / 2
        for _ in range(3):
            d = cv2.remap(e["_prof"], sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            k = z * (1 + av * d)
            sx, sy = (X - dx * (d - .35)) / k + L / 2, (Y - dy * (d - .35)) / k + A / 2
        f = cv2.remap(im, sx, sy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    if e.get("legenda"):
        _, y = grade(W, H)
        f = escurecer(f, 1 - .78 * np.clip((y / H - .6) / .32, 0, 1) ** .8)
        if "_txt" not in e:
            from PIL import Image, ImageDraw
            from .desenho import cabe
            tam = cabe(c.fontes["forte"], e["legenda"], int(76 * c.k), int(W * .86))
            fo = letra(c.fontes["forte"], tam)
            x0, y0, x1, y1 = fo.getbbox(e["legenda"])
            t = Image.new("RGBA", (int(x1 - x0) + 8, int(y1 - y0) + 8), (0, 0, 0, 0))
            from .estilo import rgb
            ImageDraw.Draw(t).text((4 - x0, 4 - y0), e["legenda"], font=fo, fill=(*rgb(c.cores["texto"]), 255))
            e["_txt"], e["_meio"] = pronta(t), W / 2
            if e["_prof"] is not None and W > H:      # a legenda fica onde a foto está mais longe, e não em cima do assunto
                p, tw = e["_prof"], t.width
                perto = lambda m: float(p[int(A * .74):int(A * .9), int(max(0, (m - tw / 2) * L / W)):int((m + tw / 2) * L / W)].mean())
                lados = [W * .07 + tw / 2, W * .93 - tw / 2] if tw < W * .56 else []
                m = min(lados, key=perto, default=W / 2)
                if perto(m) < perto(W / 2) - .08:
                    e["_meio"] = m
        t, s, mx = e["_txt"], expo((c.lt - .3) / .5), e["_meio"]
        x, y = mx - t.shape[1] / 2, H * .87 - t.shape[0]
        colar(f, t, x, y + 40 * (1 - s), s)
        g = np.zeros_like(f)
        cv2.line(g, P16((mx - t.shape[1] / 2 * s, H * .9)), P16((mx + t.shape[1] / 2 * s, H * .9)), c.neon, 4, cv2.LINE_AA, 4)
        f = neon(f, g, .8, s)
    return f


def medir_foto(plano, e, alvo):
    """Profundidade da foto com o Depth Anything Small, lisa o bastante para nada rasgar."""
    import torch
    from transformers import AutoImageProcessor, AutoModelForDepthEstimation
    from .comum import modelo
    im = _cobrir(e["imagem"], int(plano.proj.W * 1.12), int(plano.proj.H * 1.12))
    d = str(modelo("profundidade"))
    pr, md = AutoImageProcessor.from_pretrained(d, local_files_only=True), AutoModelForDepthEstimation.from_pretrained(d, local_files_only=True).eval()
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    with torch.no_grad():
        q = md.to(dev)(**pr(images=im[..., ::-1].copy(), return_tensors="pt").to(dev)).predicted_depth[0].float().cpu().numpy()
    a, b = np.percentile(q, (2, 98))
    q = np.clip((q - a) / max(b - a, 1e-6), 0, 1).astype(np.float32)
    n = max(3, q.shape[1] // 60) | 1
    q = cv2.GaussianBlur(cv2.dilate(q, np.ones((n, n))), (0, 0), n * .8)
    np.save(alvo, cv2.resize(q, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC).astype(np.float32))


FUNDO = {"foco": foco_fundo, "aneis": aneis_fundo, "atras": atras_fundo, "contorno": contorno_fundo}
FRENTE = {"rosto": rosto, "pontos": pontos_luz, "malha": malha, "objeto": objeto, "traco": traco, "dedos": dedos, "presos": presos, "contorno": contorno}
TELA = {"celular": celular, "foto": foto}
