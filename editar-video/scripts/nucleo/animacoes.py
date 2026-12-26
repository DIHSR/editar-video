"""Transforma cada item do plano em uma animação pronta, com fundo transparente quando fica ao lado da pessoa."""
import concurrent.futures as cf
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

from . import estilo
from .catalogo import MOTOR, E
from .comum import FPS, MODELOS_HTML, Problema, casa, digital, diga, ficha, gravar, ler, marca, trocar

_trava = threading.Lock()


def precisa(e) -> bool:
    return e["tipo"] in MOTOR and e["tipo"] != "legenda"


def arquivo(plano, e) -> Path:
    return plano.proj / "animacoes" / f"{_marca(plano, e)}.{'mp4' if E[e['tipo']]['lugar'] == 'cheia' else 'mov'}"


def _dados(plano, e) -> dict:
    d = {k: v for k, v in e.items() if k not in ("i", "tipo", "de", "ate", "ini", "fim", "n0", "n1", "zona", "lado", "motivo", "em", "cala_legenda")}
    if e["tipo"] == "encerramento":
        d["nome"] = plano.estilo.get("nome")
    if e["tipo"] in ("encerramento", "nome") and _logo(plano):
        d["logo"] = digital(_logo(plano))
    return {"W": plano.proj.W, "H": plano.proj.H, "D": round((e["n1"] - e["n0"]) / FPS, 4), "zona": e.get("zona"), "lado": e.get("lado"), "cores": plano.cores, "dados": d}


def _logo(plano):
    p = plano.estilo.get("logo")
    return Path(p) if p and Path(p).exists() else None


def _marca(plano, e) -> str:
    if "_marca" not in e:
        f = estilo.fontes(plano.estilo)
        e["_marca"] = marca(_dados(plano, {k: v for k, v in e.items() if k != "_marca"}), e["tipo"], [digital(p) for p in f.values()],
                            *[digital(MODELOS_HTML / x) for x in ("base.js", "base.css", "pagina.html", f"modelos/{e['tipo']}.js")])
    return e["_marca"]


def _fazer(plano, e):
    alvo = arquivo(plano, e)
    if alvo.exists():
        return 0
    f, t0 = ficha(), time.time()
    d = alvo.with_suffix("")
    shutil.rmtree(d, ignore_errors=True)
    (d / "fontes").mkdir(parents=True)
    dados = _dados(plano, {k: v for k, v in e.items() if k != "_marca"})
    for n, p in estilo.fontes(plano.estilo).items():
        shutil.copyfile(p, d / "fontes" / n)
    if dados["dados"].get("logo"):
        shutil.copyfile(_logo(plano), d / "logo")
    shutil.copyfile(Path(f["animacoes"]) / "node_modules/gsap/dist/gsap.min.js", d / "gsap.min.js")
    for n in ("base.js", "base.css"):
        shutil.copyfile(MODELOS_HTML / n, d / n)
    shutil.copyfile(MODELOS_HTML / "modelos" / f"{e['tipo']}.js", d / "modelo.js")
    cores = ":root{" + "".join(f"--{k}:{v};" for k, v in plano.cores.items()) + "}"
    html = (MODELOS_HTML / "pagina.html").read_text(encoding="utf-8")
    for a, b in (("{{W}}", str(dados["W"])), ("{{H}}", str(dados["H"])), ("{{D}}", str(dados["D"])), ("/*CORES*/", cores), ("/*DADOS*/null", json.dumps(dados, ensure_ascii=False).replace("</", "<\\/"))):
        html = html.replace(a, b)
    (d / "index.html").write_text(html, encoding="utf-8")
    tmp = d / f"saida{alvo.suffix}"
    amb = {**os.environ, "USERPROFILE": f["navegador"], "HOME": f["navegador"], "PATH": os.pathsep.join([str(Path(f["node"]).parent), str(Path(f["ffmpeg"]).parent), os.environ["PATH"]])}
    Path(f["navegador"]).mkdir(parents=True, exist_ok=True)
    cmd = [f["node"], str(Path(f["animacoes"]) / "node_modules/hyperframes/bin/hyperframes.mjs"), "render", str(d), "-o", str(tmp), "--format", alvo.suffix[1:], "--fps", str(FPS), "--quality", "high", "--workers", "2"]
    for vez in (1, 2):
        r = subprocess.run(cmd, capture_output=True, env=amb, cwd=d)
        if r.returncode == 0 and tmp.exists():
            break
        if vez == 2:
            reg = plano.proj / "animacoes" / "erro.log"
            reg.write_bytes(r.stdout + b"\n" + r.stderr)
            raise Problema(f"a animação \"{E[e['tipo']]['nome']}\" não foi criada.", f"feche outros programas pesados e rode de novo. Se repetir, troque esse efeito no plano. Detalhes em {reg}")
    trocar(tmp, alvo)
    shutil.rmtree(d, ignore_errors=True)
    s = time.time() - t0
    diga(f"  animação pronta: {E[e['tipo']]['nome']} ({s:.0f} s)")
    return s


def fazer(plano, efeitos=None):
    """Cria as animações que faltam. Duas por vez quando o computador aguenta."""
    es = [e for e in (efeitos if efeitos is not None else plano.efeitos) if precisa(e)]
    falta = [e for e in es if not arquivo(plano, e).exists()]
    if not falta:
        return
    f = ficha()
    juntos = 2 if f.get("nucleos", 4) >= 8 and f.get("memoria_gb", 8) >= 12 else 1
    diga(f"Criando {len(falta)} animaç{'ões' if len(falta) > 1 else 'ão'}...")
    t0 = time.time()
    with cf.ThreadPoolExecutor(juntos) as ex:
        list(ex.map(lambda e: _fazer(plano, e), falta))
    seg = sum((e["n1"] - e["n0"]) / FPS for e in falta)
    r = ler(casa() / "ritmo.json", {})
    r["anim_seg"], r["anim_base"] = round(max(1.5, (time.time() - t0 - 9 * len(falta) / juntos) / seg), 2), 9 / juntos
    gravar(casa() / "ritmo.json", r)
