"""Confere o vídeo pronto: olha todos os quadros, ouve a fala de novo e monta as folhas de contato."""
import difflib
import re
import shutil
import subprocess

import cv2
import numpy as np

from .catalogo import E
from .comum import FPS, Problema, cano, digital, diga, ficha, gravar, ler, relogio
from .fala import comparar, limpo, onda, ouvir
from .plano import Plano


def _junta(ts, folga=15):
    out = []
    for t in sorted(ts):
        if out and t - out[-1][1] <= folga:
            out[-1][1] = t
        else:
            out.append([t, t])
    return out


def _imagem(video, W, H, plano, n0):
    """Tela preta, tela parada e folhas de contato, em uma única leitura."""
    em_pe, dur = H > W, (ler(video.with_suffix(".json"))["n1"] - n0) / FPS
    w, h = (216, 384) if em_pe else (384, 216)
    cols, lins = (8, 4) if em_pe else (5, 7)
    passo = 15 if dur <= 100 else 30 if dur <= 900 else 60
    d = plano.proj / "revisao"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    p = cano("-i", video, "-vf", f"scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-", bufsize=w * h * 3)
    ant, preto, parado, folha, fs, k = None, [], [], [], [], 0
    seg = 0

    def fecha():
        while len(folha) % cols:
            folha.append(np.zeros((h + 26, w, 3), np.uint8))
        im = np.vstack([np.hstack(folha[i:i + cols]) for i in range(0, len(folha), cols)])
        q = d / f"folha-{len(fs) + 1:02d}.jpg"
        q.write_bytes(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 86])[1].tobytes())
        fs.append(q)
        folha.clear()
    while len(b := p.stdout.read(w * h * 3)) == w * h * 3:
        im = np.frombuffer(b, np.uint8).reshape(h, w, 3)
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        if g.mean() < 5 and g.max() < 60:
            preto.append(k)
        if ant is not None:
            seg = seg + 1 if cv2.absdiff(g, ant).mean() < .1 else 0
            if seg >= 45:
                parado.append(k)
        ant = g
        if k % passo == 0:
            n = n0 + k
            nome = next((e["tipo"] for e in plano.efeitos if e["n0"] <= n < e["n1"] and E[e["tipo"]]["canal"] == "destaque"), "")
            t = np.full((h + 26, w, 3), 24, np.uint8)
            t[26:] = im
            cv2.putText(t, f"{relogio(n / FPS)}.{int(n / FPS * 10) % 10} {nome}", (6, 19), cv2.FONT_HERSHEY_SIMPLEX, .52, (255, 255, 255), 1, cv2.LINE_AA)
            folha.append(t)
            if len(folha) == cols * lins:
                fecha()
        k += 1
    p.wait()
    if folha:
        fecha()
    return k, preto, parado, fs


def _caixas(plano, meta):
    """Texto ou painel em cima do rosto, ou saindo da tela."""
    W, H, ros, fora = plano.proj.W, plano.proj.H, {}, {}
    for a in meta["partes"]:
        for n, tipo, x0, y0, x1, y1, vale in ler(plano.proj / "partes" / f"{a}.json", []):
            m = 2 if tipo != "legenda" else 0
            if (x0 <= m or y0 <= m or x1 >= W - m or y1 >= H - m) and tipo != "aneis":
                fora.setdefault(tipo, []).append(n)
            if vale and plano.camera.tem_rosto:
                a0, b0, a1, b1 = plano.camera.caixa(n, -.05)
                s = max(0, min(x1, a1) - max(x0, a0)) * max(0, min(y1, b1) - max(y0, b0))
                if s > .05 * (a1 - a0) * (b1 - b0):
                    ros.setdefault(tipo, []).append(n)
    return ros, fora


def _volume(video):
    r = subprocess.run([ficha()["ffmpeg"], "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True).stderr.decode("utf-8", "replace")
    fim = r[r.rfind("Summary"):]
    i, p = re.search(r"I:\s+(-?[\d.]+) LUFS", fim), re.search(r"Peak:\s+(-?[\d.]+) dBFS", fim)
    return float(i[1]) if i else None, float(p[1]) if p else None


def _sincronia(som, plano, n0, n1):
    """Compara a onda da voz no vídeo pronto com a da gravação, a cada 4 s: (tempo, atraso em segundos)."""
    fonte, out = onda(plano.proj / "voz16.wav"), []

    def voz(x):   # só a faixa da fala, para os efeitos sonoros atrapalharem menos
        F, q = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / 16000)
        return np.fft.irfft(F * ((q > 150) & (q < 1600)), len(x))
    for c in plano.tempo.clipes:
        for f in range(c["f0"], c["f1"], 120):
            k, n = min(c["f1"] - f, 120), c["n0"] + f - c["f0"] - n0
            if k < 15 or n < 0 or n + k > n1 - n0:
                continue
            i = int(n / FPS * 16000)
            j, x = max(0, i - 8000), fonte[int(f / FPS * 16000):int((f + k) / FPS * 16000)]
            y = som[j:i + len(x) + 8000]
            if len(y) < len(x) or x.std() < .003:
                continue
            x, y = voz(x), voz(y)
            m = 1 << int(np.ceil(np.log2(len(x) + len(y))))
            r = np.fft.irfft(np.fft.rfft(y, m) * np.conj(np.fft.rfft(x, m)), m)[:len(y) - len(x) + 1]
            s = np.cumsum(np.r_[0, y ** 2])
            r /= np.sqrt((s[len(x):] - s[:-len(x)])[:len(r)] * (x ** 2).sum()) + 1e-9
            p = int(r.argmax())
            if r[p] > .4:
                out.append((n / FPS, (j + p - i) / 16000))
    return out


def _fala(video, plano, n0, n1):
    """Transcreve o resultado: nenhuma palavra pode ter sumido. E mede se a voz está no tempo da imagem."""
    wav = plano.proj / "revisao" / "som.wav"
    from .comum import ffmpeg
    ffmpeg("-i", video, "-vn", "-ac", 1, "-ar", 16000, "-c:a", "pcm_s16le", wav, oque="ler o som do vídeo pronto")
    som = onda(wav)
    ouv = ouvir(som)
    wav.unlink(missing_ok=True)
    esp = [{**w, "s": w["s"] - n0 / FPS, "e": w["e"] - n0 / FPS} for w in plano.tempo.ditas() if w["s"] >= n0 / FPS - .02 and w["e"] <= n1 / FPS + .02]
    difs = comparar(esp, ouv)
    if difs:   # a transcrição às vezes pula um trecho que está perfeito: ouve de novo só essas partes
        vaos, junto, t = [], [], 0.0
        for x in difs[:40]:
            p = som[max(0, int((x[0] - .5) * 16000)):int((x[1] + .5) * 16000)]
            vaos.append((t, t + len(p) / 16000))
            junto += [p, np.zeros(16000, np.float32)]
            t += len(p) / 16000 + 1
        de_novo = ouvir(np.concatenate(junto))
        ok = []
        for x, (t0, t1) in zip(difs, vaos):
            dito, quer = "".join(limpo(w["p"]) for w in de_novo if t0 - .3 <= w["ini"] <= t1 + .3), x[2].replace(" ", "")
            achado = sum(m.size for m in difflib.SequenceMatcher(None, quer, dito, autojunk=False).get_matching_blocks() if m.size > 1) / len(quer) if quer else 0
            ok.append(achado > .75)
        difs = [x for i, x in enumerate(difs) if i >= len(ok) or not ok[i]]
    return difs, _sincronia(som, plano, n0, n1)


def revisar(plano: Plano, qual="montado.mp4", com_fala=True) -> dict:
    video = plano.proj / qual
    meta = ler(video.with_suffix(".json"))
    if not video.exists() or not meta:
        raise Problema("ainda não há vídeo montado para revisar.", 'rode "montar" primeiro.')
    diga("Olhando todos os quadros...")
    n0, n1 = meta["n0"], meta["n1"]
    k, preto, parado, folhas = _imagem(video, plano.proj.W, plano.proj.H, plano, n0)
    prob, av = [], []
    q = lambda n: relogio((n0 + n) / FPS)
    if abs(k - (n1 - n0)) > 2:
        prob.append(f"O vídeo tem {k} quadros e deveria ter {n1 - n0}. Monte de novo.")
    for a, b in _junta(preto, 2):
        if b - a >= 1:
            prob.append(f"Tela preta de {q(a)} a {q(b)}.")
    for a, b in _junta(parado):
        av.append(f"Imagem parada perto de {q(max(0, a - 45))} por {(b - a + 45) / FPS:.1f} s.")
    ros, fora = _caixas(plano, meta)
    for nome, d, txt in (("rosto", ros, "em cima do rosto"), ("fora", fora, "encostando ou saindo da borda da tela")):
        for tipo, ns in d.items():
            for a, b in _junta(ns, 20):
                if b - a >= 6:
                    prob.append(f"{E[tipo]['nome']} {txt} de {relogio(a / FPS)} a {relogio(b / FPS)}.")
    vol, pico = _volume(video)
    if n1 - n0 > 25 * FPS and (vol is None or not -17.5 <= vol <= -12.5):   # em trecho curto a medida varia com a fala
        av.append(f"Volume fora do esperado ({vol} LUFS; o alvo é perto de -14,5).")
    if pico is not None and pico > -.3:
        av.append(f"Pico de som alto demais ({pico} dB).")
    if com_fala:
        diga("Ouvindo a fala do vídeo pronto...")
        difs, atraso = _fala(video, plano, n0, n1)
        av += [f"Fala diferente do esperado em {relogio(n0 / FPS + t0)}: esperado \"{a or '-'}\", ouvido \"{b or '-'}\"." for t0, _, a, b in difs]
        ruim = [(t, d) for t, d in atraso if abs(d) > .07]
        if ruim:
            prob.append(f"Som fora de sincronia perto de {relogio(n0 / FPS + ruim[0][0])}: {ruim[0][1]:+.2f} s.")
    r = {"video": digital(video), "problemas": prob, "avisos": av, "folhas": [str(f) for f in folhas], "volume": vol, "ouviu_fala": com_fala}
    gravar(plano.proj / "revisao" / "relatorio.json", r)
    return r
