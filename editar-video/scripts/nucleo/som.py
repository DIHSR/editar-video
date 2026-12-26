"""Voz cortada e tratada, mais efeitos sonoros criados por código (nenhum arquivo de terceiros)."""
import math
import re
import subprocess
import wave

import numpy as np

from .comum import FPS, ffmpeg, ficha

SR = 48000
_R = np.random.default_rng(11)


def _t(d):
    return np.arange(int(d * SR)) / SR


def _banda(d, f0, f1, q=.35, forma=.8):
    """Sopro: ruído com uma faixa que desliza de f0 a f1."""
    n, N, hop = int(d * SR), 1024, 256
    x, w, y, fr = np.pad(_R.standard_normal(n), (0, N)), np.hanning(N), np.zeros(n + N), np.fft.rfftfreq(N, 1 / SR)
    for i in range(0, n, hop):
        fc = f0 * (f1 / f0) ** (i / n)
        g = np.exp(-(np.log2((fr + 1) / fc) ** 2) / (2 * q * q))
        y[i:i + N] += np.fft.irfft(np.fft.rfft(x[i:i + N] * w) * g) * w
    y = y[:n] / (np.abs(y[:n]).max() + 1e-9)
    return y * np.sin(np.pi * np.linspace(0, 1, n) ** forma) ** 2


def _sala(y, mix=.22, d=.5):
    ir = _R.standard_normal(int(d * SR)) * np.exp(-_t(d) / (d / 5))
    ir = np.convolve(ir, np.ones(24) / 24, "same")
    ir /= np.sqrt((ir ** 2).sum())
    n = len(y) + len(ir)
    return np.pad(y, (0, len(ir))) * (1 - mix) + np.fft.irfft(np.fft.rfft(y, n) * np.fft.rfft(ir, n), n) * mix


def _sino(fs, d, q):
    t = _t(d)
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / (q / (1 + i * .5))) for i, (f, a) in enumerate(fs)) * np.minimum(1, t / .004)


def _grave():
    t = _t(.9)
    return np.sin(2 * np.pi * np.cumsum(48 + 70 * np.exp(-t / .05)) / SR) * np.exp(-t / .22) * np.minimum(1, t / .003)


def _ruido(d, q):
    return _R.standard_normal(int(d * SR)) * np.exp(-_t(d) / q)


BANCO = {  # nome: (som, volume)
    "sopro": (lambda: _banda(.6, 300, 2600), .115), "sopro_volta": (lambda: _banda(.5, 2600, 350), .10), "fino": (lambda: _banda(.28, 1500, 5200, .3), .055),
    "toque": (lambda: _sala(_sino([(988, 1), (1976, .3)], .25, .06)), .075), "toque2": (lambda: _sala(_sino([(1318, 1), (2637, .25)], .25, .06)), .065),
    "certo": (lambda: _sala(np.concatenate([_sino([(988, 1)], .07, .05), _sino([(1480, 1), (2960, .2)], .3, .09)])), .06),
    "tecla": (lambda: _ruido(.018, .0035), .04), "grave": (lambda: _sala(_grave(), .12), .19),
    "brilho": (lambda: _sala(_sino([(1318, .6), (1976, .5), (2637, .4), (3951, .2)], .8, .28), .4, .8), .045),
    "corte": (lambda: _sala(_banda(.22, 6500, 900, .5, .35), .25), .11),
    "trava": (lambda: _sala(_sino([(2093, .5), (3140, .5), (4710, .3)], .12, .02) + .3 * _ruido(.12, .004), .2), .05),
    "energia": (lambda: _sala(_banda(.9, 180, 1400, .5) * .7 + _sino([(196, .5), (392, .3)], .9, .3) * .4, .3), .07),
}


def eventos(plano):
    """(segundo, som, lado de -1 a 1): cada efeito já sabe quando soa."""
    out = []
    if not plano.bruto.get("sons", True):
        return out
    for e in plano.efeitos:
        if e.get("som") is False or e["tipo"] in ("legenda", "seguindo"):
            continue
        t, a, dur = e["tipo"], e["n0"] / FPS, (e["n1"] - e["n0"]) / FPS
        p = {"direita": .45, "esquerda": -.45}.get(e.get("lado"), 0)
        ad = lambda s, n, l=p: out.append((a + s, n, l))
        ts = [i["t"] for i in e.get("itens", []) if "t" in i]
        if t == "nome":
            ad(0, "fino", -.4)
        elif t == "frase":
            ad(-.05, "sopro")
        elif t == "lista":
            ad(-.05, "sopro_volta")
            [ad(x - .1, "toque") for x in ts]
        elif t in ("numero", "medidor"):
            ad(0, "sopro" if t == "numero" else "energia")
            c = min(1.5 if t == "numero" else 1.7, dur - e["t"] - .7)
            [ad(e["t"] + c * (1 - math.sqrt(1 - k / 12)), "tecla") for k in range(12)]
            ad(e["t"] + c - .05, "certo")
        elif t == "grafico":
            ad(-.05, "sopro_volta")
            [ad(x + .1, "toque2") for x in ts]
        elif t == "comparacao":
            ad(-.1, "sopro", 0)
            ad(e["t_errado"], "grave", -.4)
            ad(e["t_certo"] - .2, "fino", .4)
            ad(e["t_certo"], "certo", .4)
        elif t == "capitulo":
            ad(-.1, "sopro", 0)
            ad(.05, "grave", 0)
            ad(.35, "brilho", .2)
        elif t == "etapas":
            ad(-.1, "sopro", 0)
            [ad(x - .05, "toque", -.5 + k / max(1, len(ts) - 1)) for k, x in enumerate(ts)]
        elif t == "digitando":
            ad(-.1, "sopro", 0)
            n = len(e["texto"])
            d = max(.6, min(dur - 1.1, n * .055))
            k = min(n, int(d / .062))
            [ad(.4 + d * i / k, "tecla", 0) for i in range(k)]
            ad(.5 + d, "toque", .3)
        elif t == "paineis":
            ad(-.1, "sopro", 0)
            [ad(x - .25, "fino", -.4 + .8 * k / max(1, len(ts) - 1)) for k, x in enumerate(ts)]
            [ad(x + .1, "toque", -.4 + .8 * k / max(1, len(ts) - 1)) for k, x in enumerate(ts)]
        elif t == "cta":
            ad(-.05, "sopro_volta")
            [ad(x + .12, "trava") for x in ts]
            [ad(x + .4, "certo") for x in ts]
        elif t in ("encerramento", "foto"):
            ad(-.1, "energia", 0)
            ad(.35, "brilho", 0)
        elif t == "rosto":
            ad(0, "energia", 0)
            ad(.35, "trava", 0)
        elif t == "celular":
            ad(0, "sopro", 0)
            ad(dur * .42, "sopro_volta", 0)
        elif t in ("pontos", "malha", "aneis"):
            ad(0, "energia", 0)
        elif t == "objeto":
            ad(0, "brilho", 0)
            if "troca_n" in e:
                x = e["troca_n"] / FPS - a
                ad(x - .05, "sopro", 0)
                ad(x + 1.0, "toque", 0)
        elif t == "traco":
            ad(0, "fino", 0)
        elif t == "dedos":
            [out.append((n / FPS - .02, "toque" if k % 2 == 0 else "toque2", 0)) for k, n in enumerate(e["subidas"])]
        elif t == "presos":
            [ad(x - .02, "toque2", 0) for x in ts]
        elif t == "foco":
            ad(-.05, "sopro_volta", 0)
        elif t == "atras":
            ad(-.05, "sopro", 0)
            ad(.12, "grave", 0)
        elif t == "contorno":
            ad(0, "corte", 0)
            ad(.6, "energia", 0)
    return out


def _gravar(p, x):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def ler_wav(p):
    with wave.open(str(p), "rb") as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels())
    return (x if x.shape[1] == 2 else np.repeat(x, 2, 1)).astype(np.float32) / 32768


TRATO = "highpass=f=75,acompressor=threshold=-20dB:ratio=2.2:attack=8:release=140:makeup=1.5"
ALVO = -14.5


def volume_de(arq, filtro="anull"):
    """Volume percebido do arquivo inteiro, em LUFS. None se for silêncio."""
    r = subprocess.run([ficha()["ffmpeg"], "-hide_banner", "-nostats", "-i", str(arq), "-af", filtro + ",ebur128", "-f", "null", "-"], capture_output=True).stderr.decode("utf-8", "replace")
    m = re.search(r"I:\s+(-?[\d.]+) LUFS", r[r.rfind("Summary"):])
    return float(m[1]) if m and float(m[1]) > -60 else None


def _nivel(v, tmp):
    """Um ganho só para o vídeo todo: ajuste que muda no meio da fala levanta o ruído e as palavras soltas."""
    _gravar(tmp, v)
    g = 0.0
    for _ in range(2):   # a segunda volta repõe o que o limitador tirou
        i = volume_de(tmp, f"{TRATO},volume={g:.2f}dB,alimiter=limit=.79:level=0")
        g = min(24.0, max(-20.0, g + (ALVO - i if i is not None else 0)))
    tmp.unlink(missing_ok=True)
    return g


def montar(plano, saida, n0=0, n1=None):
    """Junta os trechos da voz com emenda sem estalo, ajusta o volume e soma os efeitos."""
    T, q = plano.tempo, SR // FPS
    n1 = T.quadros if n1 is None else n1
    x, out, r = ler_wav(plano.proj / "voz.wav"), [], np.linspace(0, 1, int(.006 * SR))[:, None].astype(np.float32)
    for a, b in T.voz():
        y = x[a * q:b * q].copy()
        y = np.pad(y, ((0, (b - a) * q - len(y)), (0, 0)))
        y[:len(r)] *= r
        y[-len(r):] *= r[::-1]
        out.append(y)
    v = np.concatenate(out)
    base = saida.with_suffix("")
    crua, voz, fx = base.with_name(base.name + "_crua.wav"), base.with_name(base.name + "_voz.wav"), base.with_name(base.name + "_sons.wav")
    _gravar(crua, v[n0 * q:n1 * q])
    ganho = _nivel(v, base.with_name(base.name + "_nivel.wav"))
    ffmpeg("-i", crua, "-af", f"{TRATO},volume={ganho:.2f}dB,alimiter=limit=.79:level=0", "-ar", SR, "-ac", 2, "-c:a", "pcm_s16le", voz, oque="tratar a voz")
    f, prontos = np.zeros(((n1 - n0) * q + 2 * SR, 2), np.float32), {}
    for t, nome, lado in eventos(plano):
        a = int((t - n0 / FPS) * SR)
        if not 0 <= a < (n1 - n0) * q:
            continue
        if nome not in prontos:
            y = BANCO[nome][0]()
            prontos[nome] = (y / (np.abs(y).max() + 1e-9) * BANCO[nome][1]).astype(np.float32)
        y, w = prontos[nome], (min(1, max(-1, lado)) + 1) * math.pi / 4
        m = min(len(y), len(f) - a)
        f[a:a + m] += y[:m, None] * np.float32([math.cos(w), math.sin(w)]) * 1.41
    _gravar(fx, f[:(n1 - n0) * q])
    ffmpeg("-i", voz, "-i", fx, "-filter_complex", "[0][1]amix=2:normalize=0,alimiter=limit=.84:level=0,apad", "-t", f"{(n1 - n0) / FPS:.4f}", "-c:a", "pcm_s16le", saida, oque="juntar voz e efeitos sonoros")
    for p in (crua, voz, fx):
        p.unlink(missing_ok=True)
