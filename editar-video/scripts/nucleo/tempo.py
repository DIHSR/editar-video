"""Corta a gravação e liga cada quadro e cada palavra ao tempo do vídeo final."""
import numpy as np

from .comum import FPS, Problema
from .fala import envelope, limiar, onda


class Tempo:
    def __init__(self, proj, transc, plano):
        self.ws, self.proj = transc["palavras"], proj
        n = proj.quadros
        env = envelope(onda(proj / "voz16.wav"))
        lim = limiar(env)
        pausa = float(plano.get("pausa_maxima", .45))
        fora = np.zeros(len(self.ws), bool)
        for c in [*plano.get("cortes", []), *plano.get("recados", transc["recados"])]:
            fora[int(c["de"]):int(c["ate"]) + 1] = True
        self.fora = fora
        manter = np.zeros(n, bool)
        seg = lambda t: int(np.clip(round(t * FPS), 0, n))
        i, W = 0, self.ws
        while i < len(W):
            if fora[i]:
                i += 1
                continue
            j = i
            while j + 1 < len(W) and not fora[j + 1] and W[j + 1]["ini"] - W[j]["fim"] <= pausa:
                j += 1
            t0 = self._borda(env, lim, W[i]["ini"], -1, W[i - 1]["fim"] if i else 0.0, bool(i and fora[i - 1]))
            livre = W[j + 1]["ini"] - W[j]["fim"] if j + 1 < len(W) else 9.0
            # a última palavra do vídeo ganha um respiro
            t1 = W[j]["fim"] + min(.6, livre - .05) if fora[j + 1:].all() and livre > .3 else self._borda(env, lim, W[j]["fim"], 1, W[j + 1]["ini"] if j + 1 < len(W) else n / FPS, bool(j + 1 < len(W) and fora[j + 1]))
            manter[seg(t0):max(seg(t0) + 2, seg(t1))] = True
            i = j + 1
        # gesto precisa de tempo: dentro de um efeito marcado em segundos, a pausa fica
        cortado = np.zeros(n, bool)
        for k in np.flatnonzero(fora):
            cortado[max(0, seg(W[k]["ini"]) - 2):seg(W[k]["fim"]) + 3] = True
        for e in plano.get("efeitos", []):
            if "ini" in e and "fim" in e:
                a, b = seg(float(e["ini"])), seg(float(e["fim"]))
                manter[a:b] |= ~cortado[a:b]
        for c in plano.get("cortes_tempo", []):
            manter[seg(float(c["ini"])):seg(float(c["fim"]))] = False
        # buraco de até 4 quadros sem palavra cortada não vale um corte
        d = np.flatnonzero(np.diff(np.r_[False, manter, False].astype(int)))
        for a, b in zip(d[1::2], d[2::2]):
            if b - a <= 4 and not cortado[a:b].any():
                manter[a:b] = True
        d = np.flatnonzero(np.diff(np.r_[False, manter, False].astype(int)))
        self.clipes, n0 = [], 0
        for a, b in zip(d[::2], d[1::2]):
            if b - a >= 3:
                self.clipes.append({"f0": int(a), "f1": int(b), "n0": n0})
                n0 += int(b - a)
        if not self.clipes:
            raise Problema("os cortes do plano apagariam o vídeo inteiro.", "revise a lista de cortes.")
        self.quadros, self.dur = n0, n0 / FPS
        self.fonte = np.concatenate([np.arange(c["f0"], c["f1"]) for c in self.clipes])
        self.clipe_de = np.concatenate([np.full(c["f1"] - c["f0"], k) for k, c in enumerate(self.clipes)])

    @staticmethod
    def _borda(env, lim, t, passo, vizinha, corta_colado):
        """Acha o silêncio mais próximo da palavra, sem invadir a palavra vizinha."""
        i, v = int(t * 100), int(vizinha * 100)
        if corta_colado and abs(t - vizinha) < .14:   # palavras coladas: corta no ponto mais baixo entre as duas
            a, b = sorted((v, i))
            a, b = max(0, a - 5), min(len(env), b + 5)
            return (a + int(np.argmin(env[a:b])) + .5) / 100
        limite = max(v + 2, i - 25) if passo < 0 else min(v - 2, i + 35)
        while 0 <= i + passo < len(env) and (limite - i) * passo > 0 and env[min(i, len(env) - 1)] > lim:
            i += passo
        folga = .06 if passo < 0 else .1
        r = i / 100 + passo * folga
        return max(vizinha, r) if passo < 0 else min(vizinha, r)

    def final(self, t: float) -> float | None:
        """Segundo do original -> segundo do vídeo final (None se foi cortado)."""
        f = t * FPS
        for c in self.clipes:
            if c["f0"] - .5 <= f < c["f1"] + .5:
                return max(0.0, (c["n0"] + min(max(f, c["f0"]), c["f1"]) - c["f0"]) / FPS)
        return None

    def proximo(self, t: float) -> float:
        """Como final(), mas um ponto cortado vai para o próximo trecho que ficou."""
        r = self.final(t)
        if r is None:
            r = next((c["n0"] / FPS for c in self.clipes if c["f0"] / FPS >= t), self.dur)
        return r

    def palavra(self, i: int, ponta="ini") -> float:
        i = int(i)
        if not 0 <= i < len(self.ws):
            raise Problema(f"o plano cita a palavra {i}, mas a fala vai de 0 a {len(self.ws) - 1}.", "confira os números no arquivo transcricao.txt.")
        if self.fora[i]:
            raise Problema(f"o plano usa a palavra {i} (\"{self.ws[i]['p']}\"), que está em um trecho cortado.", "aponte para uma palavra que ficou no vídeo.")
        return self.proximo(self.ws[i][ponta])

    def ditas(self) -> list[dict]:
        """Palavras que ficaram, com início e fim no vídeo final."""
        out = []
        for i, w in enumerate(self.ws):
            if self.fora[i]:
                continue
            s = self.proximo(w["ini"])
            out.append({"i": i, "p": w["p"], "s": s, "e": max(s + .05, self.proximo(w["fim"]))})
        return out

    def voz(self) -> list[tuple[int, int]]:
        return [(c["f0"], c["f1"]) for c in self.clipes]
