"""Fala: palavras com tempo, frases numeradas, pistas de erro, recado falado e conferência dos cortes."""
import difflib
import re
import unicodedata
import wave

import numpy as np

from .comum import Problema, completo, diga, gravar, ler, modelo, preparar_dlls, relogio

# Um começo "gaguejado" incentiva o modelo a escrever hesitações e repetições em vez de limpar o texto
LITERAL = "É, é... então, então eu, eu vou, vou falar. Ahn... o, o vídeo, não, peraí, deixa eu repetir. Tipo, tipo assim, né, né?"
CHAVES = ("recado de edição", "fim do recado")


def limpo(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode())


def onda(p) -> np.ndarray:
    with wave.open(str(p)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16)
        return x.reshape(-1, w.getnchannels()).mean(1).astype(np.float32) / 32768


def _whisperx(a: np.ndarray) -> list[dict]:
    preparar_dlls()
    import gc
    import logging
    logging.disable(logging.WARNING)
    import torch
    import whisperx
    for lugar, conta in (("cuda", "int8_float16"), ("cpu", "int8")):
        try:
            m = whisperx.load_model(str(modelo("fala")), lugar, compute_type=conta, language="pt",
                                    asr_options={"initial_prompt": LITERAL, "condition_on_previous_text": False, "suppress_tokens": [], "no_repeat_ngram_size": 0, "repetition_penalty": 1.0},
                                    vad_options={"chunk_size": 10})
            r = m.transcribe(a, batch_size=4, chunk_size=10)
            break
        except RuntimeError as e:
            if lugar == "cpu":
                raise
            diga("A placa de vídeo não deu conta da transcrição. Vou usar o processador, que é mais lento.", str(e).splitlines()[0][:120])
    del m
    gc.collect()
    torch.cuda.empty_cache()
    lugar = "cuda" if torch.cuda.is_available() else "cpu"
    al, meta = whisperx.load_align_model(language_code="pt", device=lugar, model_name=str(modelo("palavras")))
    r = whisperx.align(r["segments"], al, meta, a, lugar, return_char_alignments=False)
    del al
    gc.collect()
    torch.cuda.empty_cache()
    return [{"p": w["word"], "ini": w.get("start"), "fim": w.get("end")} for s in r["segments"] for w in s["words"]]


def _leve(a: np.ndarray) -> list[dict]:
    from faster_whisper import WhisperModel
    m = WhisperModel(str(modelo("fala-leve")), device="cpu", compute_type="int8")
    segs, _ = m.transcribe(a, language="pt", initial_prompt=LITERAL, condition_on_previous_text=False, word_timestamps=True, vad_filter=True,
                           vad_parameters={"min_silence_duration_ms": 400}, suppress_tokens=[], beam_size=5)
    return [{"p": w.word.strip(), "ini": w.start, "fim": w.end} for s in segs for w in s.words if w.word.strip()]


def ouvir(a: np.ndarray) -> list[dict]:
    ws = _whisperx(a) if completo() else _leve(a)
    ws = [w for w in ws if limpo(w["p"]) or w["p"].strip(" .,;:!?-")]
    ult = 0.0
    for i, w in enumerate(ws):
        if w["ini"] is None:   # números em algarismo ficam sem tempo: ocupam o vão até a próxima palavra
            prox = next((x["ini"] for x in ws[i + 1:] if x["ini"] is not None), ult + .4)
            seguidas = 1 + next((n for n, x in enumerate(ws[i + 1:]) if x["ini"] is not None), 0)
            w["ini"], w["fim"] = ult, ult + min(max(prox - ult, .2), 4.0) / seguidas
        elif w["fim"] - w["ini"] > 1.2:   # palavra esticada por cima do silêncio
            w["fim"] = w["ini"] + .8
        w["ini"], w["fim"] = round(float(max(w["ini"], ult - .05)), 3), round(float(max(w["fim"], w["ini"] + .04)), 3)
        ult = w["fim"]
    return ws


def envelope(a: np.ndarray) -> np.ndarray:
    """Volume em dB a cada 10 ms."""
    n = len(a) // 160
    return 20 * np.log10(np.sqrt((a[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-6)


def limiar(env: np.ndarray) -> float:
    """Separa fala de ruído de fundo pelo próprio áudio, porque cada microfone tem um volume."""
    ruido, voz = max(np.percentile(env, 8), -62), np.percentile(env, 92)   # silêncio digital não conta como ruído
    return float(np.clip(ruido + .42 * (voz - ruido), ruido + 5, voz - 12))


def frases(ws) -> list[tuple[int, int]]:
    out, ini = [], 0
    for i, w in enumerate(ws):
        prox = ws[i + 1] if i + 1 < len(ws) else None
        if prox is None or prox["ini"] - w["fim"] > .45 or w["p"][-1:] in ".?!" or i - ini >= 24:
            out.append((ini, i))
            ini = i + 1
    return out


def pistas(ws, fr) -> list[dict]:
    """Repetições e recomeços prováveis. Quem decide o corte é quem lê a frase."""
    out, L = [], [limpo(w["p"]) for w in ws]
    for n, (a, b) in enumerate(fr):
        for a2, b2 in fr[n + 1:n + 7]:
            x, y = L[a:b + 1], L[a2:b2 + 1]
            k = min(len(x), len(y))
            if k < 2:
                continue
            com = difflib.SequenceMatcher(None, x, y[:len(x) + 2], autojunk=False)
            igual = sum(m.size for m in com.get_matching_blocks()) / k
            if igual >= .7 or (k >= 3 and x[:3] == y[:3]):
                out.append({"tipo": "repetição", "de": a, "ate": b, "de_novo": [a2, b2]})
                break
    for i in range(1, len(ws)):
        if L[i] and L[i] == L[i - 1] and len(L[i]) > 1:
            out.append({"tipo": "palavra dobrada", "de": i - 1, "ate": i - 1, "de_novo": [i, i]})
        elif i >= 3 and L[i - 1:i + 1] == L[i - 3:i - 1] and all(L[i - 1:i + 1]):
            out.append({"tipo": "palavras dobradas", "de": i - 3, "ate": i - 2, "de_novo": [i - 1, i]})
    return sorted(out, key=lambda p: p["de"])


def _achar(L, chave, desde=0, corte=.8):
    alvo = [limpo(x) for x in chave.split()]
    junto, k = "".join(alvo), len(alvo)
    for i in range(desde, len(L)):
        for t in (k, k + 1, k - 1):
            if t >= 1 and i + t <= len(L):
                v = "".join(L[i:i + t])
                if difflib.SequenceMatcher(None, junto, v, autojunk=False).ratio() >= corte and v[:2] == junto[:2]:
                    return i, i + t - 1
    return None


def recados(ws, chaves=CHAVES) -> list[dict]:
    """Ordem dita na gravação. O trecho inteiro some do vídeo; a ordem vira item do plano."""
    L, out, i = [limpo(w["p"]) for w in ws], [], 0
    while (q := _achar(L, chaves[0], i)):
        fim = _achar(L, chaves[1], q[1] + 1)
        prox = _achar(L, chaves[0], q[1] + 1)
        if fim and (not prox or fim[0] < prox[0]):
            ate, ordem, fechado = fim[1], (q[1] + 1, fim[0] - 1), True
        else:   # sem a frase de fechamento: vai até o fim da frase ou a primeira pausa longa, nunca muito além
            teto = min(len(ws) - 1, q[1] + 25)
            ate = next((j for j in range(q[1] + 1, teto) if ws[j + 1]["ini"] - ws[j]["fim"] > 1.0 or (j > q[1] + 2 and ws[j]["p"][-1:] in ".!?")), teto)
            if prox:
                ate = min(ate, prox[0] - 1)
            ordem, fechado = (q[1] + 1, ate), False
            if ate - q[1] < 2:   # só falou do assunto, não deu ordem nenhuma
                i = q[1] + 1
                continue
        out.append({"de": q[0], "ate": ate, "ordem": " ".join(w["p"] for w in ws[ordem[0]:ordem[1] + 1]).strip(" ,.:"), "fechado": fechado})
        i = ate + 1
    return out


def transcrever(proj, chaves=CHAVES) -> dict:
    alvo = proj / "transcricao.json"
    if (t := ler(alvo)):
        if t.get("chaves") == list(chaves):
            return t
        ws = t["palavras"]
    else:
        diga("Ouvindo a sua fala (tempo de cada palavra)...")
        ws = ouvir(onda(proj / "voz16.wav"))
    if len(ws) < 3:
        raise Problema("não encontrei fala no vídeo.", "confira se o microfone gravou. A skill funciona com alguém falando em português para a câmera.")
    fr = frases(ws)
    t = {"chaves": list(chaves), "palavras": ws, "frases": fr, "pistas": pistas(ws, fr), "recados": recados(ws, chaves)}
    gravar(alvo, t, bonito=False)
    escrever_texto(proj, t)
    return t


def escrever_texto(proj, t):
    ws, linhas, ant = t["palavras"], [], 0.0
    linhas.append("Cada linha: tempo no original | primeira-última palavra | fala. (Np) é a pausa antes, em segundos.")
    for a, b in t["frases"]:
        pausa = ws[a]["ini"] - ant
        # número de cada quinta palavra ajuda a apontar o meio da frase sem contar
        txt = " ".join((f"‹{i}›" if i > a and i % 5 == 0 else "") + ws[i]["p"] for i in range(a, b + 1))
        linhas.append(f"{relogio(ws[a]['ini'])} | {a}-{b} |{f' ({pausa:.1f}p)' if pausa > .8 else ''} {txt}")
        ant = ws[b]["fim"]
    if t["pistas"]:
        linhas += ["", "POSSÍVEIS ERROS (confira lendo; nem toda repetição é erro):"]
        linhas += [f"- {p['tipo']}: {p['de']}-{p['ate']} \"{' '.join(w['p'] for w in ws[p['de']:p['ate'] + 1])[:90]}\" volta em {p['de_novo'][0]}-{p['de_novo'][1]}" for p in t["pistas"]]
    if t["recados"]:
        linhas += ["", "RECADOS DE EDIÇÃO (o trecho sai do vídeo sozinho):"]
        linhas += [f"- {r['de']}-{r['ate']}: \"{r['ordem']}\"" + ("" if r["fechado"] else "  [sem a frase de fechamento: confira onde termina]") for r in t["recados"]]
    (proj / "transcricao.txt").write_text("\n".join(linhas), encoding="utf-8")


def comparar(esperado: list[dict], ouvido: list[dict]) -> list[tuple]:
    """(início, fim, esperado, ouvido) de cada diferença entre o que deveria sobrar e o que se ouve no áudio pronto."""
    esp = [(limpo(w["p"]), w["s"], w["e"]) for w in esperado if limpo(w["p"])]
    ouv = [limpo(w["p"]) for w in ouvido if limpo(w["p"])]
    out = []
    if not esp:
        return out
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [e[0] for e in esp], ouv, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        a, b = " ".join(e[0] for e in esp[i1:i2]), " ".join(ouv[j1:j2])
        if a and b and difflib.SequenceMatcher(None, a.replace(" ", ""), b.replace(" ", "")).ratio() > .6:
            continue   # mesma palavra escrita de outro jeito
        q = esp[min(i1, len(esp) - 1)]
        out.append((q[1], esp[i2 - 1][2] if i2 > i1 else q[2], a, b))
    return out
