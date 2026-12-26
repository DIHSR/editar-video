"""Monta cada quadro: gravação com câmera virtual, fundo, efeitos, pessoa por cima, animações e transições."""
import subprocess
from types import SimpleNamespace

import cv2
import numpy as np

from . import animacoes, efeitos
from .catalogo import MOTOR, E
from .comum import FPS, Problema, cano, completo
from .desenho import Cenario, bgr, grade, misturar, sobrepor, suave
from .legenda import Legenda
from .marcos import Marcos, quais
from .medir import suave as liso
from .recorte import Mascaras
from .video import ler_quadros


class Camada:
    """Lê uma animação pronta quadro a quadro."""

    def __init__(self, arq, W, H, alfa):
        self.arq, self.W, self.H, self.ch, self.p, self.pos, self.im = arq, W, H, 4 if alfa else 3, None, 0, None

    def quadro(self, k):
        if self.p is None or k < self.pos - 1 or k > self.pos + 40:
            self.fechar()
            self.pos = k
            self.p = cano("-ss", f"{max(0, k - .3) / FPS:.6f}", "-i", self.arq, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "bgra" if self.ch == 4 else "bgr24", "-")
        while self.pos <= k:
            b = self.p.stdout.read(self.W * self.H * self.ch)
            if len(b) == self.W * self.H * self.ch:
                self.im = np.frombuffer(b, np.uint8).reshape(self.H, self.W, self.ch)
            self.pos += 1
        if self.im is None:
            raise Problema("uma animação não foi encontrada ou está incompleta.", "rode o mesmo comando de novo: ele refaz só o que falta.")
        return self.im

    def fechar(self):
        if self.p:
            self.p.stdout.close()
            self.p.terminate()
            self.p.wait()
            self.p = None


class Compositor:
    def __init__(self, plano):
        self.P, self.T, self.cam, p = plano, plano.tempo, plano.camera, plano.proj
        self.W, self.H, self.proj, self.cores = p.W, p.H, p, plano.cores
        self.cenario, self.masc = Cenario(p.W, p.H, plano.cores), Mascaras(p)
        self.gen, self.ult, self.img = None, -9, None
        self.camadas, self.leg, self.mc, self.caixas = {}, {}, {}, []
        self.C = {k: bgr(v) for k, v in plano.cores.items()}
        self._azul()
        r = plano.rosto
        self.fw_base = float(np.median(r[:, 2])) if len(r) else p.bw * .18
        self.k = min(self.W, self.H) / 1080

    # ---------- gravação ----------
    def _base(self, n):
        f = int(self.T.fonte[n])
        if f != self.ult:
            if self.gen is None or not 0 < f - self.ult < 40:
                if self.gen:
                    self.gen.close()
                self.gen, self.ult = ler_quadros(self.proj, f, self.proj.quadros - f), f - 1
            while self.ult < f:
                q = next(self.gen, None)
                self.img = q if q is not None else self.img
                self.ult += 1
        return self.img

    def fechar(self):
        if self.gen:
            self.gen.close()
        for c in self.camadas.values():
            c.fechar()

    # ---------- fundo na cor da pessoa ----------
    escuro = None

    def _azul(self):
        t = np.float32(bgr(self.cores["principal"])) / 255
        lum = float(t @ np.float32([.114, .587, .299])) + 1e-3
        t = t * min(.65, .18 / lum)
        y = np.clip((np.arange(256, dtype=np.float32) / 255 - .5) * 1.12 + .5, 0, 1) * .275
        q = np.clip(t + (y - float(t @ np.float32([.114, .587, .299])))[:, None] * .82, 0, 1) * .88 + (np.arange(256) / 255)[:, None] * .038
        self.lut = (np.clip(q, 0, 1) * 255).astype(np.uint8)[:, None]
        gx, gy = grade(self.W, self.H)
        v = (1 - .5 * gx / self.W) * (1 - .62 * np.clip(((gx - self.W / 2) / (self.W * .65)) ** 2 + ((gy - self.H * .43) / (self.H * .76)) ** 2, 0, 1))
        m = cv2.resize((np.clip(v * 1.05, 0, 1) * 255).astype(np.uint8), (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        self.vin = cv2.merge([m] * 3)

    def _fundo_azul(self, im, a, t):
        w, h = self.W // 2, self.H // 2
        g = cv2.cvtColor(cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
        livre = (cv2.dilate(cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA), np.ones((5, 5))) < 10).astype(np.float32)
        s = 1.3
        num, den = cv2.GaussianBlur(g * livre, (0, 0), s), cv2.GaussianBlur(livre, (0, 0), s)
        # perto da pessoa a cor vem da parede em volta, sem sombra da silhueta
        q = lambda x: cv2.resize(x, (w // 8, h // 8), interpolation=cv2.INTER_AREA)
        n2, d2 = cv2.GaussianBlur(q(g * livre), (0, 0), 6), cv2.GaussianBlur(q(livre), (0, 0), 6)
        longe = cv2.resize(n2 / (d2 + 1e-3), (w, h), interpolation=cv2.INTER_LINEAR)
        y = np.where(den > .02, num / (den + 1e-4), longe)
        k = np.clip(den * 1.6, 0, 1)
        y = cv2.resize(np.clip(y * k + longe * (1 - k), 0, 255).astype(np.uint8), (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        b = cv2.multiply(cv2.LUT(cv2.merge([y] * 3), self.lut.reshape(1, 256, 3)), self.vin, scale=1 / 255)
        return self.cenario.luz(b, t, .2)

    # ---------- pessoa ----------
    def _mascara(self, n, qual):
        m = self.masc.ler(qual, int(self.T.fonte[n]))
        if m is None:
            return None
        M = self.cam.matriz(n).copy()
        M[0, 0] *= self.proj.bw / m.shape[1]
        M[1, 1] *= self.proj.bh / m.shape[0]
        a = cv2.warpAffine(m, M, (self.W, self.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return cv2.convertScaleAbs(cv2.subtract(a, 31), alpha=1.25) if qual == "boa" else a

    def _halo(self, a, n):
        """Modo leve: o recorte erra pontas de cabelo e orelhas. Uma luz macia em volta da pessoa não mostra o erro."""
        x0, y0, x1, y1 = self.cam.caixa(n)
        q = 4
        m = cv2.resize(a, (self.W // q, self.H // q), interpolation=cv2.INTER_AREA)
        cv2.ellipse(m, ((float(x0 + x1) / 2 / q, float(y0 + y1) / 2 / q), (float(x1 - x0) * 1.2 / q, float(y1 - y0) / q), 0), 255, -1, cv2.LINE_AA)
        r = max(3, int(.03 * min(self.W, self.H) / q)) * 2 + 1
        m = cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))), (0, 0), .05 * min(self.W, self.H) / q)
        return cv2.resize(m, (self.W, self.H), interpolation=cv2.INTER_LINEAR)

    def _colar_pessoa(self, im, a, fundo):
        """Na borda, usa a cor de dentro da pessoa: a parede clara não vira um halo."""
        x, y, w, h = cv2.boundingRect(a)
        if not w:
            return fundo
        x0, y0, x1, y1 = max(0, x - 8), max(0, y - 8), min(self.W, x + w + 8), min(self.H, y + h + 8)
        f, m, w, h = im[y0:y1, x0:x1], a[y0:y1, x0:x1], x1 - x0, y1 - y0
        dim = max(1, w // 4), max(1, h // 4)
        ab = (cv2.resize(cv2.compare(m, 247, cv2.CMP_GT), dim, interpolation=cv2.INTER_AREA) > 250).astype(np.float32)
        num = cv2.GaussianBlur(cv2.resize(f, dim, interpolation=cv2.INTER_AREA).astype(np.float32) * ab[..., None], (0, 0), 3)
        den = cv2.GaussianBlur(ab, (0, 0), 3)
        num /= den[..., None] + 1e-4
        # só a faixa da borda precisa de conta
        iy, ix = np.nonzero(cv2.inRange(m, 1, 251))
        al = m[iy, ix].astype(np.float32) / 255
        gx, gy = ((ix + .5) * dim[0] / w - .5).astype(np.float32), ((iy + .5) * dim[1] / h - .5).astype(np.float32)
        pega = lambda q: np.concatenate([cv2.remap(q, gx[i:i + 30000, None], gy[i:i + 30000, None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0] for i in range(0, len(gx), 30000)]) if len(gx) else np.zeros((0,) + q.shape[2:], np.float32)
        cor, d = pega(num), pega(den)
        k = (np.clip((.985 - al) * 6, 0, 1) * np.clip((d - .03) * 14, 0, 1))[:, None]
        f, m = f.copy(), m.copy()
        f[iy, ix] = np.clip(f[iy, ix] * (1 - k) + cor * k, 0, 255).astype(np.uint8)
        m[iy, ix] = (al * np.clip((d - .015) * 12, 0, 1) * 255).astype(np.uint8)
        fundo[y0:y1, x0:x1] = misturar(f, fundo[y0:y1, x0:x1], m)
        return fundo

    # ---------- contexto dos efeitos ----------
    def _ctx(self, e, n):
        M, z = self.cam.matriz(n), float(self.cam.z[n])
        r = self.cam.rosto[n]
        c = SimpleNamespace(n=n, lt=(n - e["n0"]) / FPS, dur=(e["n1"] - e["n0"]) / FPS, e=e, W=self.W, H=self.H, z=z, rosto=r, proj=self.proj, cores=self.cores, fontes=self.P.fontes, cenario=self.cenario, mascara=None,
                            neon=self.C["neon"], vivo=self.C["vivo"], k=self.k, fw_base=self.fw_base, caixa=self.cam.caixa(n), caixa_em=self.cam.caixa, topo_visivel=-float(self.cam.oy[n]) / z)
        c.tr = lambda p: np.asarray(p, np.float32) * z + M[:, 2]
        c.fw, c.fh = r[2] * z, r[3] * z
        c.u = float(np.clip(c.fw / 300, .6, 1.5))
        if quais(e):
            if e["i"] not in self.mc:
                self.mc[e["i"]] = Marcos(self.P, e)
            c.m = self.mc[e["i"]]
        if e["tipo"] == "foto":
            c.marca_foto = e.get("marca_foto")
        c.marcar = lambda x0, y0, x1, y1, rosto=True: self.caixas.append([n, e["tipo"], *(round(float(v)) for v in (x0, y0, x1, y1)), bool(rosto)])
        return c

    def _pessoa(self, n, ativos):
        """Tudo o que mostra a gravação, sem as animações."""
        base = self._base(n)
        z = self.cam.z[n]
        im = cv2.warpAffine(base, self.cam.matriz(n), (self.W, self.H), flags=cv2.INTER_CUBIC if z > 1.25 else cv2.INTER_LINEAR if z >= .98 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
        azul, e = self.P.azul(n), next((e for e in ativos if e["tipo"] in efeitos.FUNDO), None)
        a = None
        if azul > 0 or e:
            a = self._mascara(n, "boa" if completo() else "rapida")
        c = self._ctx(e, n) if e else None
        if a is not None:
            f = im.copy()
            if azul > 0:
                f = self._fundo_azul(im, a, n / FPS)
                if azul < 1:
                    f = cv2.addWeighted(f, azul, im, 1 - azul, 0)
            if e:
                c.mascara = a
                f = efeitos.FUNDO[e["tipo"]](f, c)
            im = self._colar_pessoa(im, a, f) if completo() else misturar(im, f, self._halo(a, n))
        for e in ativos:
            if e["tipo"] in efeitos.FRENTE:
                c = self._ctx(e, n) if e["tipo"] not in efeitos.FUNDO else c
                im = efeitos.FRENTE[e["tipo"]](im, c)
            elif E[e["tipo"]]["lugar"] == "lado":
                im = self._sombra(im, e, n, azul)
        return im

    def _sombra(self, f, e, n, azul):
        """Leva o lado do painel para a cor escura do estilo, em degradê largo: o texto tem contraste em qualquer parede e não aparece uma borda."""
        z, k = e["zona"], suave((n - e["n0"]) / 9) * (1 if e.get("fica") else suave((e["n1"] - n) / 9))
        gx, gy = grade(self.W, self.H)
        if self.W > self.H:
            d = gx - (z["x"] - 330) if e["lado"] == "direita" else z["x"] + z["w"] + 330 - gx
            r = np.clip(d / 560, 0, 1)
        else:
            r = np.clip((gy - (z["y"] - 190)) / 330, 0, 1) if z["y"] > self.H * .3 else np.clip((z["y"] + z["h"] + 190 - gy) / 330, 0, 1)
        forte = .84 - .52 * azul
        if self.escuro is None:
            self.escuro = np.full((self.H, self.W, 3), bgr(self.cores["fundo"]), np.uint8)
        m = (k * forte * r * r * (3 - 2 * r) * 255).astype(np.uint8)
        return misturar(self.escuro, f, cv2.resize(m, (self.W, self.H), interpolation=cv2.INTER_LINEAR) if m.shape != (self.H, self.W) else m)

    # ---------- quadro final ----------
    def quadro(self, n):
        ativos = [e for e in self.P.efeitos if e["n0"] <= n < e["n1"]]
        cheia = next((e for e in ativos if E[e["tipo"]]["lugar"] == "cheia"), None)
        a = 1.0
        if cheia:
            ent = 1.0 if cheia["n0"] == 0 or cheia["tipo"] == "celular" else suave((n - cheia["n0"] + 1) / 7)
            sai = 1.0 if cheia["n1"] >= self.T.quadros else suave((cheia["n1"] - n) / 7)
            a = min(ent, sai)
        f = None
        if cheia is None or a < 1 or cheia["tipo"] == "celular":
            f = self._pessoa(n, [e for e in ativos if e is not cheia])
        if cheia:
            t = cheia["tipo"]
            if t in efeitos.TELA:
                c = self._ctx(cheia, n)
                g = efeitos.TELA[t](f, c)
            else:
                g = self._animacao(cheia, n)
            if a < 1:   # troca com aproximação e leve desfoque
                z = 1 + .16 * a
                q = cv2.warpAffine(f, np.float32([[z, 0, self.W * (1 - z) / 2], [0, z, self.H * (1 - z) / 2]]), (self.W, self.H), flags=cv2.INTER_LINEAR)
                b = 1 + int(12 * a) * 2
                f = cv2.addWeighted(g, a, cv2.blur(q, (b, b)), 1 - a, 0)
            else:
                f = g
        if not f.flags.writeable:
            f = f.copy()
        for e in ativos:
            if e is cheia:
                continue
            if e["tipo"] == "legenda":
                if any(o.get("cala_legenda") and o["n0"] - 3 <= n < o["n1"] - 3 for o in ativos):
                    continue
                if e["i"] not in self.leg:
                    self.leg[e["i"]] = Legenda(self.P, e)
                q = self.leg[e["i"]].desenhar(f, (n - e["n0"]) / FPS)
                if q and n % 3 == 0:
                    self.caixas.append([n, "legenda", *(round(v) for v in q), cheia is None])
            elif e["tipo"] in MOTOR:
                q = sobrepor(f, self._animacao(e, n))
                if q and n % 3 == 0 and e["n0"] + 20 < n < e["n1"] - 14:
                    self.caixas.append([n, e["tipo"], q[0], q[1], q[0] + q[2], q[1] + q[3], True])
        return f

    def _animacao(self, e, n):
        if e["i"] not in self.camadas:
            self.camadas[e["i"]] = Camada(animacoes.arquivo(self.P, e), self.W, self.H, E[e["tipo"]]["lugar"] != "cheia")
        return self.camadas[e["i"]].quadro(n - e["n0"])
