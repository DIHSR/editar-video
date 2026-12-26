"""Prepara a gravação: 30 quadros por segundo, tamanho certo, cor normal e áudio separado."""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

from .comum import FPS, Problema, Projeto, cano, diga, ffmpeg, ficha, gravar, marca, trocar

TIPOS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".mts", ".wmv", ".3gp"}


def sondar(p: Path) -> dict:
    if not p.exists():
        raise Problema(f"não achei o vídeo {p}.", "confira o nome e a pasta. Dica: arraste o arquivo para a janela do Claude Code para colar o caminho certo.")
    if p.suffix.lower() not in TIPOS:
        raise Problema(f"{p.name} não parece ser um vídeo.", "use um arquivo MP4, MOV, MKV, AVI ou WEBM.")
    r = subprocess.run([ficha()["ffprobe"], "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)], capture_output=True)
    d = json.loads(r.stdout or b"{}")
    v = next((s for s in d.get("streams", []) if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in d.get("streams", []) if s["codec_type"] == "audio"), None)
    if r.returncode or not v:
        raise Problema(f"não consegui abrir {p.name}. O arquivo pode estar incompleto ou corrompido.", "teste abrir o vídeo no player. Se ele não abrir, copie de novo da câmera ou do celular.")
    if not a:
        raise Problema("o vídeo não tem som, e a edição depende da sua fala.", "use a gravação original com áudio.")
    giro = next((abs(int(float(s["rotation"]))) for s in v.get("side_data_list", []) if "rotation" in s), 0)
    w, h = int(v["width"]), int(v["height"])
    if giro % 180 == 90:
        w, h = h, w
    dur = float(d["format"].get("duration") or v.get("duration") or 0)
    if dur < 2:
        raise Problema("o vídeo tem menos de 2 segundos.", "use uma gravação mais longa.")
    return {"w": w, "h": h, "dur": dur, "hdr": v.get("color_transfer") in ("smpte2084", "arib-std-b67"), "codec": v.get("codec_name")}


def preparar(caminho, vertical=False) -> Projeto:
    p = Path(caminho).expanduser().resolve()
    s = sondar(p)
    em_pe = s["h"] > s["w"]
    if em_pe:
        vertical = True
    pasta = p.with_name(p.stem + "-edicao")
    if vertical:
        W, H = 1080, 1920
        bh = 1920 if em_pe else max(1080, min(1920, s["h"] // 2 * 2))
        bw = 1080 if em_pe else round(bh * s["w"] / s["h"] / 2) * 2
    else:
        W, H, bw, bh = 1920, 1080, 1920, 1080
    ident = marca(str(p), p.stat().st_size, int(p.stat().st_mtime), [W, H, bw, bh], "v1")
    if (pasta / "projeto.json").exists() and Projeto(pasta).dados["ident"] == ident and (pasta / "base.mp4").exists():
        return Projeto(pasta)
    try:
        pasta.mkdir(exist_ok=True)
        (pasta / ".teste").write_text("x")
        (pasta / ".teste").unlink()
    except OSError:
        raise Problema(f"não tenho permissão para criar a pasta da edição em {p.parent}.", "copie o vídeo para a pasta Vídeos ou Documentos e tente de novo.")
    livre = shutil.disk_usage(pasta).free / 1e9
    precisa = 2 + s["dur"] / 60 * .7
    if livre < precisa:
        raise Problema(f"o disco tem {livre:.0f} GB livres e esta edição precisa de cerca de {precisa:.0f} GB.", "libere espaço e tente de novo.")
    diga(f"Preparando {p.name} ({s['dur']:.0f} s, {s['w']}x{s['h']}{', HDR' if s['hdr'] else ''})...")
    cor = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv," if s["hdr"] else ""
    vf = f"{cor}scale={bw}:{bh}:force_original_aspect_ratio=increase:flags=lanczos:out_color_matrix=bt709:out_range=tv,crop={bw}:{bh},fps={FPS}:start_time=0,setsar=1,format=yuv420p"
    tmp = pasta / "base.tmp.mp4"
    ffmpeg("-i", p, "-map", "0:v:0", "-an", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-g", "15", "-bf", "0",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", tmp, oque="preparar o vídeo")
    trocar(tmp, pasta / "base.mp4")
    n = json.loads(subprocess.run([ficha()["ffprobe"], "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "json", str(pasta / "base.mp4")], capture_output=True).stdout)["streams"][0]["nb_read_packets"]
    n = int(n)
    # o áudio começa no mesmo zero do vídeo e tem exatamente a mesma duração
    ffmpeg("-i", p, "-map", "0:a:0", "-af", f"aresample=48000:async=1:first_pts=0,apad,atrim=end={n / FPS:.5f}", "-ac", "2", "-c:a", "pcm_s16le", pasta / "voz.wav", oque="separar o áudio")
    ffmpeg("-i", pasta / "voz.wav", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", pasta / "voz16.wav", oque="separar o áudio")
    gravar(pasta / "projeto.json", {"ident": ident, "video": str(p), "nome": p.stem, "quadros": n, "base_w": bw, "base_h": bh, "saida_w": W, "saida_h": H, "hdr": s["hdr"]})
    return Projeto(pasta)


def ler_quadros(proj, f0: int, n: int, w=None, h=None, passo=1):
    """Entrega quadros BGR da base, a partir do quadro f0."""
    bw, bh = w or proj.bw, h or proj.bh
    vf = (f"select=not(mod(n\\,{passo}))," if passo > 1 else "") + (f"scale={bw}:{bh}:flags=area" if w else "null")
    c = cano("-ss", f"{max(0, f0 - .5) / FPS:.5f}", "-i", proj / "base.mp4", "-frames:v", n, "-vf", vf, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "bgr24", "-", bufsize=bw * bh * 3)
    try:
        for _ in range(n):
            b = c.stdout.read(bw * bh * 3)
            if len(b) < bw * bh * 3:
                break
            yield np.frombuffer(b, np.uint8).reshape(bh, bw, 3)
    finally:
        c.stdout.close()
        c.terminate()
        c.wait()
