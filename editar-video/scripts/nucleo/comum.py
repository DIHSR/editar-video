"""Peças usadas por todos os módulos: caminhos, erros em português, ffmpeg e arquivos JSON."""
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
import warnings
from functools import lru_cache
from pathlib import Path

FPS = 30
SKILL = Path(__file__).resolve().parents[2]
MODELOS_HTML = SKILL / "templates"
FONTES = SKILL / "assets" / "fontes"


class Problema(Exception):
    """Erro para a pessoa ler: o que aconteceu e o que fazer."""

    def __init__(self, oque, fazer):
        super().__init__(oque, fazer)   # os dois, para o erro atravessar de um processo para o outro
        self.oque, self.fazer = oque, fazer

    def __str__(self):
        return self.oque


def casa() -> Path:
    return Path(os.environ.get("EDITAR_VIDEO_CASA") or Path.home() / ".editar-video")


@lru_cache
def ficha() -> dict:
    """O que o instalador deixou pronto neste computador."""
    p = Path(os.environ.get("EDITAR_VIDEO_FICHA") or casa() / "instalado.json")
    if not p.exists():
        raise Problema("as ferramentas ainda não foram instaladas.", 'rode "diagnostico" e depois "instalar".')
    f = json.loads(p.read_text(encoding="utf-8-sig"))
    if os.environ.get("EDITAR_VIDEO_SEM_PLACA"):
        f["modo"], f["placa"] = "leve", None
    return f


def completo() -> bool:
    return ficha()["modo"] == "completo"


def modelo(nome: str) -> Path:
    p = Path(ficha().get("modelos_em", {}).get(nome) or Path(ficha()["modelos"]) / nome)
    if not p.exists():
        raise Problema(f"falta o modelo {nome}.", 'rode "instalar" de novo. Ele baixa só o que falta.')
    return p


def ler(p, padrao=None):
    p = Path(p)
    if not p.exists():
        return padrao
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise Problema(f"o arquivo {p.name} está com erro de escrita na linha {e.lineno}, coluna {e.colno}: {e.msg}.", "corrija esse ponto do arquivo e rode de novo.")


def gravar(p, dados, bonito=True):
    """Grava em arquivo temporário e troca no fim: uma queda de energia não deixa arquivo pela metade."""
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_name(p.name + ".tmp")
    t.write_text(json.dumps(dados, ensure_ascii=False, indent=1 if bonito else None), encoding="utf-8")
    trocar(t, p)


def trocar(origem, destino):
    """No Windows o antivírus ou o player podem segurar o arquivo por um instante."""
    for i in range(8):
        try:
            os.replace(origem, destino)
            return
        except PermissionError:
            time.sleep(.25 * (i + 1))
    raise Problema(f"não consegui gravar {Path(destino).name}, porque outro programa está usando esse arquivo.", "feche o player de vídeo ou o editor que está com ele aberto e rode de novo.")


def marca(*partes) -> str:
    h = hashlib.sha256()
    for p in partes:
        h.update((p if isinstance(p, str) else json.dumps(p, ensure_ascii=False, sort_keys=True)).encode())
    return h.hexdigest()[:16]


@lru_cache(maxsize=1024)
def _digital(p, tam, mod) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def digital(p) -> str:
    s = Path(p).stat()
    return _digital(str(p), s.st_size, s.st_mtime_ns)


def ffmpeg(*args, oque="processar o vídeo", entrada=None) -> bytes:
    r = subprocess.run([ficha()["ffmpeg"], "-hide_banner", "-nostdin", "-v", "error", "-y", *map(str, args)], capture_output=True, input=entrada)
    if r.returncode:
        fim = r.stderr.decode("utf-8", "replace").strip().splitlines()[-3:]
        if any("No space left" in x for x in fim):
            raise Problema("o disco ficou cheio.", "libere espaço e rode de novo. O que já foi feito não se perde.")
        raise Problema(f"não consegui {oque}. Detalhe técnico: {' / '.join(fim)}", "rode de novo. Se repetir, veja references/problemas.md.")
    return r.stdout


def cano(*args, escrever=False, **k):
    """ffmpeg ligado por cano, para ler ou escrever quadros."""
    return subprocess.Popen([ficha()["ffmpeg"], "-hide_banner", "-v", "error" if escrever else "quiet", "-y", *map(str, args)],
                            stdin=subprocess.PIPE if escrever else subprocess.DEVNULL, stdout=subprocess.DEVNULL if escrever else subprocess.PIPE, **k)


def relogio(s: float) -> str:
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def duracao_texto(s: float) -> str:
    if s < 90:
        return "cerca de 1 minuto"
    m = round(s / 60)
    if m < 60:
        return f"cerca de {m} minutos"
    h, m = divmod(int(round(m / 10)) * 10, 60)
    return f"cerca de {h}h{m:02d}" if m else f"cerca de {h} hora{'s' if h > 1 else ''}"


def diga(*a):
    print(*a, flush=True)


PARE = threading.Event()   # uma parte falhou: as outras não gastam mais tempo


class Parada(Exception):
    pass


class Projeto:
    """Pasta <nome>-edicao ao lado do vídeo, com tudo o que a edição produz."""

    def __init__(self, pasta):
        self.pasta = Path(pasta).resolve()   # as animações rodam em outra pasta: caminho relativo se perde
        self.dados = ler(self.pasta / "projeto.json")
        if not self.dados:
            raise Problema(f"a pasta {self.pasta} não é um projeto desta skill.", 'rode "analisar" com o vídeo primeiro.')
        self.W, self.H, self.quadros = self.dados["saida_w"], self.dados["saida_h"], self.dados["quadros"]
        self.bw, self.bh = self.dados["base_w"], self.dados["base_h"]
        self.vertical = self.H > self.W

    def __truediv__(self, nome):
        return self.pasta / nome

    @staticmethod
    def achar(alvo):
        """Aceita a pasta do projeto ou o próprio vídeo."""
        p = Path(alvo).expanduser()
        if (p / "projeto.json").exists():
            return Projeto(p)
        q = p.with_name(p.stem + "-edicao")
        if (q / "projeto.json").exists():
            return Projeto(q)
        raise Problema(f"não achei a análise de {p.name}.", 'rode "analisar" com esse vídeo primeiro.')


def preparar_dlls():
    """No Windows, o leitor de fala usa as DLLs da NVIDIA que vêm com o PyTorch."""
    import torch
    lib = str(Path(torch.__file__).parent / "lib")
    os.add_dll_directory(lib)
    os.environ["PATH"] = lib + os.pathsep + os.environ["PATH"]


# Nada desta skill manda dados de uso para fora nem procura modelo novo na internet
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", PYANNOTE_METRICS_ENABLED="0",
                  DO_NOT_TRACK="1", HYPERFRAMES_NO_TELEMETRY="1", NLTK_DATA=str(casa() / "nltk_data"), TF_CPP_MIN_LOG_LEVEL="3", GLOG_minloglevel="3")
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
