"""Separa a pessoa do fundo: BEN2 com placa NVIDIA, ou um modelo leve no processador."""
import queue
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from .comum import PARE, Parada, casa, completo, diga, duracao_texto, gravar, ler, marca, modelo
from .medir import rosto_por_quadro
from .video import ler_quadros


def pasta(proj, qual):
    return proj / "mascaras" / qual


def tamanho(proj):
    e = min(1.0, 1920 / max(proj.bw, proj.bh))
    return int(proj.bw * e) // 2 * 2, int(proj.bh * e) // 2 * 2


def _corridas(fs):
    """Agrupa quadros da gravação em trechos contínuos."""
    out = []
    for f in sorted(fs):
        if out and f == out[-1][1] + 1:
            out[-1][1] = f
        else:
            out.append([f, f])
    return out


class _Gravador:
    def __init__(self):
        self.q = queue.Queue(16)
        self.t = threading.Thread(target=self._roda, daemon=True)
        self.t.start()

    def _roda(self):
        while (x := self.q.get()) is not None:
            tmp = x[0].with_suffix(".tmp.png")
            cv2.imwrite(str(tmp), x[1], [cv2.IMWRITE_PNG_COMPRESSION, 2]) if str(tmp).isascii() else tmp.write_bytes(cv2.imencode(".png", x[1], [cv2.IMWRITE_PNG_COMPRESSION, 2])[1].tobytes())
            tmp.replace(x[0])
            self.q.task_done()
        self.q.task_done()

    def por(self, p, im):
        self.q.put((p, im))

    def esperar(self):
        self.q.join()

    def fim(self):
        self.q.put(None)
        self.t.join()


def abrir_mascara(p):
    """cv2.imread não abre caminhos com acento no Windows."""
    return cv2.imdecode(np.frombuffer(p.read_bytes(), np.uint8), 0) if p.exists() else None


def carregar_ben2():
    import torch
    from safetensors.torch import load_file
    d = modelo("recorte")
    sys.path.insert(0, str(d))
    import BEN2
    m = BEN2.BEN_Base()
    m.load_state_dict(load_file(str(d / "model.safetensors")))
    return m.cuda().eval(), torch


def boa(proj, quadros):
    """1 quadro sim, 1 não; onde a pessoa se mexe rápido, todos."""
    d, (w, h) = pasta(proj, "boa"), tamanho(proj)
    d.mkdir(parents=True, exist_ok=True)
    arq = lambda f: d / f"{f}.png"
    runs = _corridas(quadros)
    base = {f for a, b in runs for f in range(a, b + 1) if (f - a) % 2 == 0 or f == b}
    falta = {f for f in base if not arq(f).exists()}
    rapidos = _rapidos(runs, arq) if not falta else None
    if not falta and not rapidos:
        return
    from PIL import Image
    diga(f"Recortando você do fundo: {len(falta) or len(rapidos)} imagens, {duracao_texto(len(falta or rapidos) * (ler(casa() / 'ritmo.json', {}) or {}).get('boa', 1.9))}.")
    m, torch = carregar_ben2()
    g = _Gravador()
    try:
        for fs in (falta, None):
            fs = _rapidos(runs, arq) if fs is None else fs
            t0, feitos = time.time(), 0
            for a, b in _corridas_folga(fs):
                for k, im in enumerate(ler_quadros(proj, a, b - a + 1, w, h)):
                    if PARE.is_set():
                        raise Parada
                    if a + k not in fs:
                        continue
                    with torch.no_grad():
                        r = m.inference(Image.fromarray(im[..., ::-1].copy()))
                    g.por(arq(a + k), np.array(r.getchannel("A")))
                    feitos += 1
                    if feitos % 100 == 0:
                        diga(f"  recorte: {feitos} de {len(fs)}")
            if feitos >= 20:
                gravar(casa() / "ritmo.json", {**(ler(casa() / "ritmo.json") or {}), "boa": round((time.time() - t0) / feitos, 2)})
            g.esperar()
    finally:
        g.fim()
        del m
        torch.cuda.empty_cache()


def _corridas_folga(fs, folga=8):
    out = []
    for f in sorted(fs):
        if out and f - out[-1][1] <= folga:
            out[-1][1] = f
        else:
            out.append([f, f])
    return out


def _rapidos(runs, arq):
    out = set()
    for a, b in runs:
        ant = abrir_mascara(arq(a))
        for f in [*range(a + 2, b + 1, 2)]:
            x = abrir_mascara(arq(f))
            if x is not None and ant is not None and not arq(f - 1).exists() and (cv2.absdiff(x[::2, ::2], ant[::2, ::2]) > 90).mean() > .0035:
                out.add(f - 1)
            ant = x
    return out


BLOCO = 900      # quadros que dividem as mesmas testemunhas (30 s)


def _testemunhas(tem, b):
    """Quadros espalhados pelo bloco e pela vizinhança, sempre os mesmos para o bloco inteiro."""
    c = [f for f in tem if (b - .4) * BLOCO <= f < (b + 1.4) * BLOCO]
    return [c[int(i)] for i in np.unique(np.linspace(0, len(c) - 1, 24).round())] if c else []


def _sem_ciscos(a):
    """Apaga pontinhos soltos, longe da pessoa. A máscara tem buracos e dedos separados: só sai o que é minúsculo."""
    p = cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    n, r, e, _ = cv2.connectedComponentsWithStats((p > 12).astype(np.uint8), connectivity=8)
    some = [i for i in range(1, n) if e[i, cv2.CC_STAT_AREA] < p.size * 2.2e-4]
    if not some:
        return a
    m = cv2.dilate(np.isin(r, some).astype(np.uint8), np.ones((3, 3), np.uint8))
    a = a.copy()
    a[cv2.resize(m, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_NEAREST) > 0] = 0
    return a


def firmar(proj, quadros):
    """O recorte às vezes perde por um instante o que está parado, como o encosto da cadeira.

    Para cada ponto, vale a maioria: se ele tem a mesma cor em muitos outros momentos e neles quase sempre
    faz parte da pessoa, continua fazendo. O que se move não tem testemunhas e fica como o recorte decidiu.
    Acima da testa nada é acrescentado: cabelo e parede podem ter a mesma cor, e a cabeça sobe e desce.
    """
    de, para = pasta(proj, "boa"), pasta(proj, "firme")
    para.mkdir(parents=True, exist_ok=True)
    tem = sorted(int(p.stem) for p in de.glob("*.png") if p.stem.isdigit())
    perto = {f + d for f in quadros for d in (-1, 0, 1)}
    estado, blocos = ler(para / "blocos.json") or {}, {}
    for f in tem:
        if f in perto:
            blocos.setdefault(f // BLOCO, []).append(f)
    e = 960 / max(proj.bw, proj.bh)
    w, h, lista = int(proj.bw * e) // 2 * 2, int(proj.bh * e) // 2 * 2, []
    for b, fs in blocos.items():
        T = _testemunhas(tem, b)
        s = marca(T, 2)
        if estado.get(str(b)) != s:
            for f in range(b * BLOCO, (b + 1) * BLOCO):
                (para / f"{f}.png").unlink(missing_ok=True)
            estado[str(b)] = s
        falta = {f for f in fs if not (para / f"{f}.png").exists()}
        if falta and len(T) >= 8:
            lista.append((T, falta))
    gravar(para / "blocos.json", estado)
    if not lista:
        return
    diga("Firmando o contorno...")
    macio, R = lambda im: cv2.GaussianBlur(im, (0, 0), 1.6), rosto_por_quadro(proj) * e
    with ThreadPoolExecutor(4) as ex:
        for T, falta in lista:
            ref = []
            for f in T:
                im = next(ler_quadros(proj, f, 1, w, h), None)
                if im is not None:
                    ref.append((macio(im), cv2.resize(abrir_mascara(de / f"{f}.png"), (w, h), interpolation=cv2.INTER_AREA)))

            def um(f, im):
                a, g = abrir_mascara(de / f"{f}.png"), macio(im)
                vota, soma = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint16)
                for r, m in ref:
                    d = cv2.absdiff(g, r)
                    igual = cv2.compare(cv2.max(cv2.max(d[..., 0], d[..., 1]), d[..., 2]), 15, cv2.CMP_LT)
                    vota = cv2.add(vota, cv2.bitwise_and(igual, 1))
                    soma = cv2.add(soma, cv2.bitwise_and(m, igual), dtype=cv2.CV_16U)
                v = vota.astype(np.float32)
                media = soma.astype(np.float32) / (255 * np.maximum(v, 1))
                u = np.clip((media - .38) / .24, 0, 1) * np.clip((v / len(ref) - .3) / .2, 0, 1)
                sobe = np.clip(u * 255 - cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA), 0, 255)
                sobe = cv2.GaussianBlur(cv2.morphologyEx(sobe.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), (0, 0), 1)
                if len(R):
                    x, y, l, t = R[f, :4]
                    sobe[:max(0, int(y + .2 * t)), max(0, int(x - .3 * l)):max(0, int(x + 1.3 * l))] = 0
                if sobe.max() > 8:
                    a = cv2.add(a, cv2.resize(sobe, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR))
                a = _sem_ciscos(a)
                p = para / f"{f}.png"
                q = p.with_suffix(".tmp")
                q.write_bytes(cv2.imencode(".png", a, [cv2.IMWRITE_PNG_COMPRESSION, 2])[1].tobytes())
                q.replace(p)
            js = []
            for a0, b0 in _corridas_folga(falta):
                for k, im in enumerate(ler_quadros(proj, a0, b0 - a0 + 1, w, h)):
                    if PARE.is_set():
                        raise Parada
                    if a0 + k in falta:
                        js.append(ex.submit(um, a0 + k, im.copy()))
                        if len(js) > 24:
                            js.pop(0).result()
            for j in js:
                j.result()


def assinatura(proj, quadros):
    """Muda quando o recorte daquele trecho muda: a montagem sabe que precisa refazer a parte."""
    e = ler(pasta(proj, "firme") / "blocos.json") or {}
    return [e.get(str(b)) for b in sorted({int(f) // BLOCO for f in quadros})]


def _guiado(guia, m, r=10, eps=6e-4):
    """Filtro guiado: a borda do recorte pequeno segue a borda da imagem."""
    k = (2 * r + 1, 2 * r + 1)
    f = lambda x: cv2.boxFilter(x, -1, k)
    mg, mm = f(guia), f(m)
    a = (f(guia * m) - mg * mm) / (f(guia * guia) - mg * mg + eps)
    return f(a) * guia + f(mm - a * mg)


def rapida(proj, quadros):
    """Modo leve: basta para escurecer o fundo com uma borda macia."""
    import mediapipe as mp
    from .medir import imagem_mp
    d = pasta(proj, "rapida")
    d.mkdir(parents=True, exist_ok=True)
    arq = lambda f: d / f"{f}.png"
    fs = {f for a, b in _corridas(quadros) for f in range(a, b + 1) if ((f - a) % 2 == 0 or f == b) and not arq(f).exists()}
    if not fs:
        return
    diga(f"Separando você do fundo: {len(fs)} imagens.")
    v = mp.tasks.vision
    s = v.ImageSegmenter.create_from_options(v.ImageSegmenterOptions(base_options=mp.tasks.BaseOptions(model_asset_buffer=modelo("recorte_leve.tflite").read_bytes()), running_mode=v.RunningMode.IMAGE, output_confidence_masks=True, output_category_mask=False))
    e = 640 / max(proj.bw, proj.bh)
    w, h, g, t0 = int(proj.bw * e) // 2 * 2, int(proj.bh * e) // 2 * 2, _Gravador(), time.time()
    for a, b in _corridas_folga(fs):
        for k, im in enumerate(ler_quadros(proj, a, b - a + 1, w, h)):
            if PARE.is_set():
                raise Parada
            if a + k in fs:
                fundo = s.segment(imagem_mp(im)).confidence_masks[0].numpy_view().reshape(h, w)
                q = _guiado(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255, 1 - fundo.astype(np.float32))
                g.por(arq(a + k), (np.clip((q - .2) / .6, 0, 1) * 255).astype(np.uint8))
    g.fim()
    s.close()
    if len(fs) >= 20:
        gravar(casa() / "ritmo.json", {**(ler(casa() / "ritmo.json") or {}), "rapida": round((time.time() - t0) / len(fs), 3)})


def preparar(plano, n0=0, n1=None):
    b, r = plano.quadros_mascara(n0, n1)
    fo = plano.tempo.fonte
    if b and completo():
        boa(plano.proj, {int(fo[n]) for n in b})
        firmar(plano.proj, {int(fo[n]) for n in b})
    if r:
        rapida(plano.proj, {int(fo[n]) for n in r})


class Mascaras:
    """Lê a máscara do quadro; se faltar, usa a média das vizinhas."""

    def __init__(self, proj):
        self.p, self.c = proj, {}

    def _um(self, qual, f):
        if (qual, f) not in self.c:
            if len(self.c) > 12:
                self.c.pop(next(iter(self.c)))
            m = abrir_mascara(pasta(self.p, "firme") / f"{f}.png") if qual == "boa" else None
            self.c[qual, f] = m if m is not None else abrir_mascara(pasta(self.p, qual) / f"{f}.png")
        return self.c[qual, f]

    def ler(self, qual, f):
        m = self._um(qual, f)
        for d in (1, 2, 3):
            if m is not None:
                return m
            z = [x for x in (self._um(qual, f - d), self._um(qual, f + d)) if x is not None]
            m = cv2.addWeighted(z[0], .5, z[1], .5, 0) if len(z) == 2 else z[0] if z else None
        return m
