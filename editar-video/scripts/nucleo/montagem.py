"""Prepara, monta em partes que podem ser retomadas e junta com o som."""
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import threading
import time
from pathlib import Path

import cv2
import numpy as np

from . import animacoes, efeitos, estilo, marcos, recorte, som
from .catalogo import E
from .comum import FPS, PARE, Parada, Problema, Projeto, cano, casa, completo, digital, diga, duracao_texto, ffmpeg, ficha, gravar, ler, marca, relogio, trocar
from .plano import Plano

TAM = 300
CODIGO = ("quadro.py", "desenho.py", "efeitos.py", "legenda.py", "camera.py", "marcos.py")


def espaco(proj, quadros):
    livre, precisa = shutil.disk_usage(proj.pasta).free / 1e9, 1.5 + quadros * .0012
    if livre < precisa:
        raise Problema(f"há só {livre:.1f} GB livres no disco, e esta etapa precisa de uns {precisa:.1f} GB.", "libere espaço e rode de novo. O que já foi feito não se perde.")


def _limpo(e):
    return {k: v for k, v in e.items() if not k.startswith("_") and k not in ("motivo", "i")}


def _marca_parte(plano, a, b):
    es = [_limpo(e) for e in plano.efeitos if e["n0"] < b + 2 and e["n1"] > a - 2]
    c = plano.camera
    h = hashlib.sha256()
    for v in (c.z, c.ox, c.oy):
        h.update(np.round(v[a:b], 2).tobytes())
    h.update(np.round([plano.azul(n) for n in range(a, b)], 3).tobytes())
    h.update(plano.tempo.fonte[a:b].tobytes())
    d = Path(__file__).parent
    imgs = [digital(e["imagem"]) for e in es if e.get("imagem")]
    return marca(json.dumps(es, ensure_ascii=False, sort_keys=True, default=str), a, b, h.hexdigest(), plano.cores, [digital(p) for p in plano.fontes.values()], digital(plano.proj / "base.mp4"), imgs, completo(), recorte.assinatura(plano.proj, plano.tempo.fonte[a:b]), [digital(d / x) for x in CODIGO])


def _fazer_parte(pasta, a, b, alvo, fios):
    cv2.setNumThreads(fios)
    from .quadro import Compositor
    plano = Plano(Projeto(pasta))
    _marcar_fotos(plano)
    alvo, W, H = Path(alvo), plano.proj.W, plano.proj.H
    tmp, q = alvo.with_suffix(".tmp.mp4"), Compositor(plano)
    p = cano("-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", FPS, "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", 17, "-g", 60,
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-threads", fios, "-video_track_timescale", 15360, tmp, escrever=True)
    try:
        for n in range(a, b):
            p.stdin.write(memoryview(np.ascontiguousarray(q.quadro(n))).cast("B"))
        p.stdin.close()
        if p.wait():
            raise Problema(f"não consegui gravar o trecho de {relogio(a / FPS)}.", "confira o espaço em disco e rode de novo.")
    except (BrokenPipeError, OSError):
        p.kill()
        raise Problema(f"a gravação do trecho de {relogio(a / FPS)} parou no meio.", "confira o espaço em disco e rode de novo.")
    finally:
        q.fechar()
    gravar(alvo.with_suffix(".json"), q.caixas, bonito=False)
    trocar(tmp, alvo)
    return b - a


def _marcar_fotos(plano):
    for e in plano.efeitos:
        if e["tipo"] == "foto":
            e["marca_foto"] = marca(digital(e["imagem"]), plano.proj.W, plano.proj.H)


def preparar(plano, n0=0, n1=None):
    """Animações no processador e recorte na placa correm juntos."""
    n1 = plano.tempo.quadros if n1 is None else n1
    es, erro = [e for e in plano.efeitos if e["n0"] < n1 and e["n1"] > n0], []

    def anima():
        try:
            animacoes.fazer(plano, es)
        except BaseException as x:   # volta para a conversa principal com a mensagem certa
            erro.append(x)
            PARE.set()
    t = threading.Thread(target=anima, daemon=True)
    t.start()
    try:
        marcos.preparar(plano, es)
        _marcar_fotos(plano)
        for e in es:
            if e["tipo"] == "foto" and completo():
                p = plano.proj / "medidas" / f"prof_{e['marca_foto']}.npy"
                p.parent.mkdir(exist_ok=True)
                if not p.exists():
                    diga("Medindo a profundidade da foto...")
                    efeitos.medir_foto(plano, e, p)
        recorte.preparar(plano, n0, n1)
    except Parada:
        pass
    finally:
        t.join()
    if erro:
        raise erro[0]


def montar(plano, n0=0, n1=None, saida="montado.mp4"):
    """Só refaz as partes que mudaram."""
    proj, n1 = plano.proj, plano.tempo.quadros if n1 is None else n1
    espaco(proj, n1 - n0)
    preparar(plano, n0, n1)
    d = proj / "partes"
    d.mkdir(exist_ok=True)
    _marcar_fotos(plano)
    ps = [(a, min(n1, a + TAM)) for a in range(n0, n1, TAM)]
    if len(ps) > 1 and ps[-1][1] - ps[-1][0] < 45:
        ps[-2:] = [(ps[-2][0], ps[-1][1])]
    arq = [d / f"{_marca_parte(plano, a, b)}.mp4" for a, b in ps]
    falta = [i for i, p in enumerate(arq) if not p.exists() or not p.with_suffix(".json").exists()]
    if falta:
        f = ficha()
        nuc, mem = f.get("nucleos") or os.cpu_count() or 4, f.get("memoria_gb") or 8
        k = max(1, min(len(falta), nuc // 3, int(mem // 3.5), 4))
        diga(f"Montando {len(falta)} parte{'s' if len(falta) > 1 else ''} do vídeo" + (f" ({len(ps) - len(falta)} já {'estava pronta' if len(ps) - len(falta) == 1 else 'estavam prontas'})" if len(falta) < len(ps) else "") + "...")
        t0, feitos = time.time(), 0
        total = sum(ps[i][1] - ps[i][0] for i in falta)
        with cf.ProcessPoolExecutor(k) as ex:
            js = [ex.submit(_fazer_parte, str(proj.pasta), *ps[i], str(arq[i]), max(1, nuc // k // 2)) for i in falta]
            for j in cf.as_completed(js):
                feitos += j.result()
                s = (time.time() - t0) / feitos * (total - feitos)
                diga(f"  {feitos * 100 // total}% montado" + (f", faltam {duracao_texto(s)}" if s > 45 else ""))
        if total >= 150:
            gravar(casa() / "ritmo.json", {**(ler(casa() / "ritmo.json") or {}), "quadro": round((time.time() - t0) / total, 4)})
    diga("Ajustando a voz e os sons...")
    wav, lista, alvo = d / "som.wav", d / "lista.txt", proj / saida
    som.montar(plano, wav, n0, n1)
    lista.write_text("".join(f"file '{p.name}'\n" for p in arq), encoding="utf-8")
    tmp = alvo.with_suffix(".tmp.mp4")
    ffmpeg("-f", "concat", "-safe", 0, "-i", lista, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{(n1 - n0) / FPS:.4f}", "-movflags", "+faststart", tmp, oque="juntar as partes")
    wav.unlink(missing_ok=True)
    trocar(tmp, alvo)
    gravar(proj / (Path(saida).stem + ".json"), {"n0": n0, "n1": n1, "partes": [p.stem for p in arq]})
    return alvo


def escolher_trecho(plano, seg=12.0):
    """Trecho da prévia: o que mostra mais efeitos diferentes, começando em uma emenda ou pausa."""
    T, n = plano.tempo, int(seg * FPS)
    if T.quadros <= n * 1.25:
        return 0, T.quadros
    melhor = (-1, 0)
    for a0 in {0, *(max(0, e["n0"] - 24) for e in plano.efeitos), *(max(0, e["n1"] + 24 - n) for e in plano.efeitos)}:
        a0 = min(a0, T.quadros - n)
        a = min((c["n0"] for c in T.clipes if abs(c["n0"] - a0) < 20), key=lambda x: abs(x - a0), default=a0)
        a = min(a, T.quadros - n)
        dentro = [e for e in plano.efeitos if e["n0"] >= a - 2 and e["n1"] <= a + n + 6]
        meio = sum(max(0, min(e["n1"], a + n) - max(e["n0"], a)) for e in plano.efeitos if E[e["tipo"]]["canal"] == "destaque") / n
        nota = 2 * len({e["tipo"] for e in dentro}) + meio
        if nota > melhor[0] + 1e-6:
            melhor = (nota, a)
    return melhor[1], melhor[1] + n


def previa(plano, em=None, seg=12.0):
    n0, n1 = escolher_trecho(plano, seg) if em is None else (max(0, int(em * FPS)), min(plano.tempo.quadros, int((em + seg) * FPS)))
    if n1 - n0 < 30:
        raise Problema("o ponto escolhido para a prévia fica fora do vídeo.", f"o vídeo editado tem {relogio(plano.tempo.dur)}.")
    diga(f"Prévia de {relogio(n0 / FPS)} a {relogio(n1 / FPS)} do vídeo editado.")
    return montar(plano, n0, n1, "previa.mp4")
