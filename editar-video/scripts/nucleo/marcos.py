"""Pontos do rosto, das mãos e do corpo (MediaPipe), medidos só nos trechos que usam."""
import json

import cv2
import numpy as np

from .comum import FPS, diga, digital, marca, modelo, trocar
from .medir import detector_maos, imagem_mp, suave
from .video import ler_quadros

FOLGA = 4
PRECISA = {"pontos": "rm", "malha": "rmc", "objeto": "m", "traco": "m", "dedos": "m", "presos": "c"}
MAO = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (0, 17), (17, 18), (18, 19), (19, 20)]
CORPO = [(11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 24)]


def quais(e) -> str:
    q = PRECISA.get(e["tipo"], "")
    if e["tipo"] == "pontos":
        q = {"rosto": "r", "maos": "m"}.get(e.get("alvo"), "rm")
    if e["tipo"] == "presos":
        q = ("c" if any(i["onde"].startswith("ombro") for i in e["itens"]) else "") + ("m" if any(i["onde"].startswith("mao") for i in e["itens"]) else "")
    return q


def ligacoes():
    """Linhas do rosto, guardadas junto do modelo para não carregar o MediaPipe em cada processo."""
    import mediapipe as mp
    c = mp.tasks.vision.FaceLandmarksConnections
    par = lambda xs: [(x.start, x.end) for x in xs]
    return {"contorno": par(c.FACE_LANDMARKS_CONTOURS), "rede": par(c.FACE_LANDMARKS_TESSELATION)}


def _arquivo(plano, e):
    a, b = max(0, e["n0"] - FOLGA), min(plano.tempo.quadros, e["n1"] + FOLGA)
    f = plano.tempo.fonte[a:b]
    return plano.proj / "medidas" / f"{marca('3', quais(e), f.tolist(), digital(plano.proj / 'base.mp4'))}.npz", a, f


def _detectores(q):
    import mediapipe as mp
    v, B = mp.tasks.vision, mp.tasks.BaseOptions
    d = {}
    if "r" in q:
        d["r"] = v.FaceLandmarker.create_from_options(v.FaceLandmarkerOptions(base_options=B(model_asset_buffer=modelo("pontos_rosto.task").read_bytes()), running_mode=v.RunningMode.VIDEO, num_faces=1))
    if "c" in q:
        d["c"] = v.PoseLandmarker.create_from_options(v.PoseLandmarkerOptions(base_options=B(model_asset_buffer=modelo("pontos_corpo.task").read_bytes()), running_mode=v.RunningMode.VIDEO))
    if "m" in q:
        d["m"] = detector_maos(conf=.45)
    return d


def medir_efeito(plano, e):
    """Grava os pontos do efeito, um conjunto por quadro final."""
    alvo, _, fonte = _arquivo(plano, e)
    if alvo.exists():
        return
    q, p, n = quais(e), plano.proj, len(fonte)
    esc = min(1.0, 1280 / max(p.bw, p.bh))
    w, h = int(p.bw * esc) // 2 * 2, int(p.bh * esc) // 2 * 2
    D, un = _detectores(q), np.float32([p.bw, p.bh])
    R, C, M = (np.full(s, np.nan, np.float32) for s in ((n, 478, 2), (n, 33, 2), (2, n, 21, 2)))
    ult, k = {}, 0
    while k < n:   # lê cada trecho contínuo da gravação de uma vez
        j = k
        while j + 1 < n and fonte[j + 1] == fonte[j] + 1:
            j += 1
        for i, im in enumerate(ler_quadros(p, int(fonte[k]), j - k + 1, w, h)):
            x, ms, z = imagem_mp(im), int((k + i) * 1000 / FPS), k + i
            if "r" in D and (s := D["r"].detect_for_video(x, ms).face_landmarks):
                R[z] = np.float32([[a.x, a.y] for a in s[0][:478]]) * un
            if "c" in D and (s := D["c"].detect_for_video(x, ms).pose_landmarks):
                C[z] = np.float32([[a.x, a.y] if a.visibility > .4 else [np.nan] * 2 for a in s[0]]) * un
            if "m" in D:
                s = D["m"].detect_for_video(x, ms)
                achadas = [(np.float32([[a.x, a.y] for a in lm]) * un, 0 if hd[0].category_name == "Left" else 1, hd[0].score) for hd, lm in zip(s.handedness, s.hand_landmarks)]
                livres = {0, 1}
                for pt, lado, _ in sorted(achadas, key=lambda a: -a[2]):
                    # quem estava perto no quadro anterior continua sendo a mesma mão
                    perto = [(np.linalg.norm(ult[m][1] - pt[9]), m) for m in livres if m in ult and z - ult[m][0] < 8]
                    tam = np.linalg.norm(pt[9] - pt[0]) + 1
                    m = min(perto)[1] if perto and min(perto)[0] < 1.6 * tam else lado if lado in livres else next(iter(livres), None)
                    if m is None:
                        continue
                    livres.discard(m)
                    M[m, z], ult[m] = pt, (z, pt[9])
        k = j + 1
    for d in D.values():
        d.close()
    alvo.parent.mkdir(exist_ok=True)
    tmp = alvo.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, rosto=_firme(R, 3), corpo=_firme(C, 7), maos=np.stack([_firme(M[0], 3), _firme(M[1], 3)]))
    trocar(tmp, alvo)


def _firme(x, janela):
    """Preenche falhas curtas e tira o tremor, sem inventar pontos em falhas longas."""
    s, n = x.reshape(len(x), -1).copy(), len(x)
    if not n or not s.shape[1]:
        return x
    for c in range(s.shape[1]):
        v = ~np.isnan(s[:, c])
        if v.sum() < 3:
            continue
        i = np.flatnonzero(v)
        d = np.interp(np.arange(n), i, s[i, c])
        for a, b in zip(i, i[1:]):
            if b - a > 9:
                d[a + 1:b] = np.nan
        d[:i[0]], d[i[-1] + 1:] = np.nan, np.nan
        bom = ~np.isnan(d)
        q = np.flatnonzero(np.diff(np.r_[False, bom, False].astype(int)))
        for a, b in zip(q[::2], q[1::2]):
            d[a:b] = suave(d[a:b, None], min(janela, b - a))[:, 0]
        s[:, c] = d
    return s.reshape(x.shape)


def preparar(plano, efeitos):
    es = [e for e in efeitos if quais(e) and not _arquivo(plano, e)[0].exists()]
    if any(e["tipo"] in ("pontos", "malha") for e in efeitos) and not (plano.proj / "medidas" / "ligacoes.json").exists():
        (plano.proj / "medidas").mkdir(exist_ok=True)
        (plano.proj / "medidas" / "ligacoes.json").write_text(json.dumps(ligacoes()))
    if es:
        diga("Medindo mãos e corpo nos trechos com efeito...")
    for e in es:
        medir_efeito(plano, e)


class Marcos:
    """Pontos de um efeito, consultados pelo quadro final."""

    def __init__(self, plano, e):
        arq, self.a, _ = _arquivo(plano, e)
        with np.load(arq) as z:
            self.r, self.c, self.m = z["rosto"], z["corpo"], z["maos"]
        self.n = len(self.r)

    def _i(self, n):
        return min(max(0, n - self.a), self.n - 1)

    def rosto(self, n):
        x = self.r[self._i(n)]
        return None if np.isnan(x[0, 0]) else x

    def corpo(self, n):
        return self.c[self._i(n)]

    def mao(self, m, n):
        x = self.m[m, self._i(n)]
        return None if np.isnan(x[:, 0]).any() else x

    def ponto(self, m, n, idx, jan=2):
        """Média de alguns pontos da mão em uma janela curta: movimento liso."""
        i = self._i(n)
        x = self.m[m, max(0, i - jan):i + jan + 1][:, idx]
        x = x[~np.isnan(x).any((1, 2))]
        return None if np.isnan(self.m[m, i, 0, 0]) or not len(x) else x.mean((0, 1))
