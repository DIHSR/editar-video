"""Mede rosto (YuNet) e mãos (MediaPipe) no vídeo todo e acha onde cada gesto acontece."""
import concurrent.futures as cf
import os
import warnings

import cv2
import numpy as np

from .comum import FPS, Projeto, diga, ficha, gravar, ler, modelo
from .video import ler_quadros

PASSO = 3          # mede 10 vezes por segundo; o que falta é interpolado
PONTAS = (4, 8, 12, 16, 20)
cv2.setNumThreads(2)
warnings.filterwarnings("ignore", category=RuntimeWarning)


def detector_rosto(w, h):
    dados = np.frombuffer(modelo("rosto.onnx").read_bytes(), np.uint8)
    return cv2.FaceDetectorYN.create("onnx", dados, np.empty(0, np.uint8), (w, h), .6, .3, 50)


def detector_maos(video=True, conf=.5):
    import mediapipe as mp
    v = mp.tasks.vision
    return v.HandLandmarker.create_from_options(v.HandLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_buffer=modelo("pontos_mao.task").read_bytes()), num_hands=2,
                                                running_mode=v.RunningMode.VIDEO if video else v.RunningMode.IMAGE, min_hand_detection_confidence=conf, min_tracking_confidence=conf))


def imagem_mp(bgr):
    import mediapipe as mp
    return mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))


def _pedaco(pasta, f0, n):
    p = Projeto(pasta)
    e = min(1.0, 960 / max(p.bw, p.bh))
    w, h = int(p.bw * e) // 2 * 2, int(p.bh * e) // 2 * 2
    fr = min(1.0, 640 / max(w, h))
    rw, rh = int(w * fr), int(h * fr)
    yn, mm, R, M = detector_rosto(rw, rh), detector_maos(), [], []
    esc = np.float32([p.bw / w, p.bh / h])
    for k, im in enumerate(ler_quadros(p, f0, n, w, h, PASSO)):
        f = f0 + k * PASSO
        _, d = yn.detect(cv2.resize(im, (rw, rh), interpolation=cv2.INTER_AREA))
        if d is not None and len(d):
            r = max(d, key=lambda q: q[2] * q[3] * q[14])   # a maior e mais certa: quem fala para a câmera
            R.append([f, *(r[:14].reshape(7, 2) * np.float32([p.bw / rw, p.bh / rh])).ravel(), r[14], len(d)])
        q = mm.detect_for_video(imagem_mp(im), int(f * 1000 / FPS))
        for hd, lm in zip(q.handedness, q.hand_landmarks):
            pt = np.float32([[a.x * w, a.y * h] for a in lm]) * esc
            M.append([f, 0 if hd[0].category_name == "Left" else 1, hd[0].score, *pt.ravel()])
    mm.close()
    return R, M


def medir(proj) -> dict:
    alvo = proj / "medidas.npz"
    if not alvo.exists():
        n, nucleos = proj.quadros, os.cpu_count() or 4
        k = max(1, min(4, nucleos // 3, n // 300))
        cortes = [i * n // k // PASSO * PASSO for i in range(k)] + [n]
        diga("Medindo rosto e mãos...")
        with cf.ProcessPoolExecutor(k) as ex:
            res = list(ex.map(_pedaco, [str(proj.pasta)] * k, cortes[:-1], [b - a for a, b in zip(cortes, cortes[1:])]))
        R, M = [x for r, _ in res for x in r], [x for _, m in res for x in m]
        tmp = proj / "medidas.tmp.npz"
        np.savez_compressed(tmp, rosto=np.float32(R).reshape(-1, 17), maos=np.float32(M).reshape(-1, 45))
        os.replace(tmp, alvo)
    with np.load(alvo) as z:
        return {"rosto": z["rosto"], "maos": z["maos"]}


def suave(x: np.ndarray, janela: int) -> np.ndarray:
    """Média móvel com peso maior no centro, sem encolher as pontas."""
    if janela < 3 or len(x) < 3:
        return x
    k = np.hanning(janela + 2)[1:-1]
    k /= k.sum()
    b = np.pad(x.reshape(len(x), -1), ((janela // 2, janela - 1 - janela // 2), (0, 0)), mode="edge")
    return np.stack([np.convolve(c, k, "valid") for c in b.T], 1).reshape(x.shape)


def rosto_por_quadro(proj, med=None) -> np.ndarray:
    """(quadros, 14): caixa x,y,w,h e 5 pontos do rosto, interpolados e suavizados."""
    r, n = (med or medir(proj))["rosto"], proj.quadros
    if len(r) < 3:
        return np.empty((0, 14), np.float32)
    # tira detecções isoladas longe da trajetória (um quadro na parede, por exemplo)
    c = r[:, 1:3] + r[:, 3:5] / 2
    med_c = np.stack([np.median(c[max(0, i - 6):i + 7], 0) for i in range(len(c))])
    r = r[np.linalg.norm(c - med_c, axis=1) < np.median(r[:, 3]) * 1.1]
    q = np.arange(n)
    return np.stack([suave(np.interp(q, r[:, 0], r[:, 1 + i]), 7) for i in range(14)], 1).astype(np.float32)


# ---------- gestos ----------
def dedos_abertos(p: np.ndarray) -> np.ndarray:
    """5 valores: quanto cada dedo está esticado (acima de 0 = levantado)."""
    pulso, palma = p[0], np.linalg.norm(p[9] - p[0]) + 1e-3
    out = [(np.linalg.norm(p[4] - p[17]) - np.linalg.norm(p[2] - p[17]) * 1.08) / palma]
    for a, b in ((8, 6), (12, 10), (16, 14), (20, 18)):
        out.append((np.linalg.norm(p[a] - pulso) - np.linalg.norm(p[b] - pulso) * 1.05) / palma)
    return np.float32(out)


def _trechos(sim, minimo, folga):
    """Junta amostras verdadeiras em trechos, aceitando pequenos buracos."""
    out, ini, ult = [], None, None
    for i, s in enumerate(sim):
        if s:
            ini = i if ini is None else ini
            ult = i
        elif ini is not None and i - ult > folga:
            out.append((ini, ult))
            ini = None
    if ini is not None:
        out.append((ini, ult))
    return [(a, b) for a, b in out if b - a + 1 >= minimo]


def _series(proj, med):
    n = proj.quadros // PASSO + 1
    S = np.full((2, n, 21, 2), np.nan, np.float32)
    for m in med["maos"]:
        if m[2] >= .5:
            S[int(m[1]), int(m[0]) // PASSO] = m[3:].reshape(21, 2)
    return S


LEVANTADO = np.float32([.36, .25, .25, .25, .22])   # o polegar quase sempre fica um pouco aberto


def _contagens(U, V, A, hz):
    """Dedos que sobem um depois do outro (1, 2, 3...) sem baixar os anteriores."""
    n, subidas = len(V), []
    for d in range(5):
        for i in range(1, n):
            if V[i] and U[i, d] and not U[i - 1, d] and U[i:i + 5, d].sum() >= min(3, n - i):
                subidas.append((i, d))
    out, cad = [], []

    def fecha():
        if len(cad) < 3:
            return
        t = [c[0] for c in cad]
        if sum(b - a >= .25 * hz for a, b in zip(t, t[1:])) < len(t) - 2 or t[-1] - t[0] < .7 * hz:
            return   # a mão só abriu de uma vez
        fim, dd = t[-1], [c[1] for c in cad]
        baixo = 0
        for i in range(t[-1], n):
            baixo = 0 if V[i] and U[i, dd].sum() >= len(dd) - 1 else baixo + 1
            if baixo > 3:
                break
            fim = i if not baixo else fim
        out.append((t, dd, fim))

    for i, d in sorted(subidas):
        firme = cad and all(U[max(0, i - 2):i + 3, c[1]].any() for c in cad)
        if cad and firme and i - cad[-1][0] <= 3 * hz and d not in [c[1] for c in cad]:
            cad.append((i, d))
        else:
            fecha()
            antes = U[max(0, i - 1)] if V[max(0, i - 1)] else np.zeros(5, bool)
            cad = [(i, d)] if antes.sum() == 0 else []
    fecha()
    return out


def gestos(proj, med, ws) -> list[dict]:
    """Trechos do original (em segundos) em que cada efeito de mão tem gesto de verdade."""
    S, out, hz = _series(proj, med), [], FPS / PASSO
    r = rosto_por_quadro(proj, med)
    if not len(r):
        return out
    larg = float(np.median(r[:, 2]))
    V = ~np.isnan(S[..., 0, 0])
    A = np.zeros((2, S.shape[1], 5), np.float32)
    for m in range(2):
        for i in np.flatnonzero(V[m]):
            A[m, i] = dedos_abertos(S[m, i])
    pal = []
    for m in range(2):
        nome = ("esquerda", "direita")[m]   # mão da própria pessoa
        U = A[m] > LEVANTADO
        cont = _contagens(U, V[m], A[m], hz)
        for t, dd, fim in cont:
            out.append({"gesto": "dedos", "mao": nome, "ini": max(0, t[0] / hz - .2), "fim": (fim + 1) / hz, "quantos": len(t), "um_a_um": True, "subidas": [round(x / hz, 2) for x in t], "dedos": dd})
        # mostra 2, 3 ou 4 dedos de uma vez e segura
        q, alto = U.sum(1), S[m, :, 0, 1] - np.nanmin(S[m, :, PONTAS, 1], axis=0) if V[m].any() else np.zeros(S.shape[1])
        tam = np.linalg.norm(S[m, :, 9] - S[m, :, 0], axis=1)
        for k in (2, 3, 4):
            # o indicador participa e os outros estão bem dobrados: evita mão relaxada
            nitido = V[m] & (q == k) & U[:, 1] & (np.sort(A[m], 1)[:, 4 - k + 0] < .12) & (np.nan_to_num(alto) > 1.5 * np.nan_to_num(tam, nan=9e9))
            for a, b in _trechos(nitido, int(.9 * hz), 2):
                if not any(t[0] - 3 <= a <= f + 3 for t, _, f in cont):
                    out.append({"gesto": "dedos", "mao": nome, "ini": a / hz, "fim": (b + 1) / hz, "quantos": k, "um_a_um": False, "subidas": [round(a / hz, 2)] * k, "dedos": [int(d) for d in np.flatnonzero(np.median(U[a:b + 1], 0) > .5)][:k]})
        # desenho no ar: indicador esticado, os outros dobrados, e a ponta anda bastante
        aponta = V[m] & (A[m, :, 1] > .1) & (A[m, :, 3] < .15) & (A[m, :, 4] < .2)
        for a, b in _trechos(aponta, int(1.5 * hz), 4):
            pt = S[m, a:b + 1, 8]
            pt = pt[~np.isnan(pt[:, 0])]
            passo, caixa = np.linalg.norm(np.diff(suave(pt, 3), axis=0), axis=1), np.ptp(pt, axis=0)
            if passo.sum() > 4 * larg and caixa.max() > 1.1 * larg:
                out.append({"gesto": "traco", "mao": nome, "ini": a / hz, "fim": (b + 1) / hz})
        aberta = V[m] & ((A[m, :, 1:] > .1).sum(1) >= 3)
        pal += [(m, a / hz, (b + 1) / hz) for a, b in _trechos(aberta, int(1.0 * hz), 3)]
    # objeto que passa: uma mão aberta e, logo em seguida, a outra
    for m, a, b in pal:
        nome = ("esquerda", "direita")[m]
        par = next(((x, y) for k, x, y in sorted(pal, key=lambda p: p[1]) if k != m and a + .8 <= x <= b + .8 and y > b), None)
        if par:
            out.append({"gesto": "troca", "mao": nome, "ini": a, "fim": par[1], "troca": round(max(a + .8, min(b, par[0] + .1)), 2)})
        if b - a >= 1.5:
            out.append({"gesto": "palma", "mao": nome, "ini": a, "fim": b})
    for g in out:
        g["ini"], g["fim"] = round(float(g["ini"]), 2), round(float(g["fim"]), 2)
        g["fala"] = " ".join(w["p"] for w in ws if w["fim"] > g["ini"] and w["ini"] < g["fim"])[:140]
    return sorted(out, key=lambda g: g["ini"])


def analisar(proj, ws) -> dict:
    med = medir(proj)
    r, n = med["rosto"], proj.quadros // PASSO + 1
    rq = rosto_por_quadro(proj, med)
    visto = len(np.unique(r[:, 0])) / n if len(r) else 0
    d = {"rosto_visto": round(float(visto), 2), "mais_de_uma_pessoa": bool(len(r) and (r[:, 16] > 1).mean() > .4)}
    if len(rq):
        cx, cy = np.median(rq[:, 0] + rq[:, 2] / 2) / proj.bw, np.median(rq[:, 1] + rq[:, 3] / 2) / proj.bh
        d.update(centro=[round(float(cx), 3), round(float(cy), 3)], altura_rosto=round(float(np.median(rq[:, 3]) / proj.bh), 3),
                 lado_livre="direita" if cx < .47 else "esquerda" if cx > .53 else "os dois")
    d["gestos"] = gestos(proj, med, ws)
    gravar(proj / "analise.json", d)
    return d
