"""Comando único da skill editar-video. Use sempre pelo ev.ps1, que escolhe o Python certo."""
import argparse
import filecmp
import os
import shutil
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from nucleo.comum import FPS, Problema, Projeto, casa, completo, digital, diga, duracao_texto, ficha, gravar, ler, relogio  # noqa: E402


def lista(a):
    from nucleo.catalogo import texto_lista
    try:
        c = completo()
    except Problema:
        c = True
    diga(texto_lista(c))


def estilo(a):
    from nucleo import estilo as es
    novo = {k: getattr(a, k) for k in ("principal", "destaque", "neon", "fonte", "logo", "nome", "profissao")}
    if a.padrao:
        novo = {**novo, **{k: "" for k in ("principal", "destaque", "neon", "fonte")}}   # nome, profissão e logo ficam
    e = es.mudar(**novo) if any(v is not None for v in novo.values()) else es.carregar()
    nomes = {"principal": "Cor principal", "destaque": "Cor de destaque", "neon": "Cor do neon", "fonte": "Fonte", "logo": "Logo", "nome": "Nome", "profissao": "Profissão"}
    if e["principal"].upper() != es.PADRAO["principal"] and e["neon"].upper() == es.PADRAO["neon"]:
        e = {**e, "neon": f"{es.paleta(e)['neon']} (acompanha a cor principal)"}
    diga("Estilo guardado para os próximos vídeos:")
    for k, n in nomes.items():
        diga(f"  {n}: {Path(e[k]).name if k in ('fonte', 'logo') and e[k] else e[k] or 'não definido'}")


def analisar(a):
    from nucleo import fala, medir, video
    ficha()
    p = video.preparar(a.video, a.vertical)
    t = fala.transcrever(p, tuple(x.strip() for x in a.recado.split("|")) if a.recado else fala.CHAVES)
    fala.escrever_texto(p, t)
    d = medir.analisar(p, t["palavras"])
    diga(f"\nAnálise pronta: {p.pasta}")
    diga(f"Gravação: {relogio(p.quadros / FPS)}, saída {'vertical 9:16' if p.vertical else 'horizontal 16:9'} em {p.W}x{p.H}.")
    if not t["palavras"]:
        diga("ATENÇÃO: não ouvi nenhuma fala neste vídeo.")
    if d["rosto_visto"] < .5:
        diga(f"ATENÇÃO: o rosto aparece em só {d['rosto_visto']:.0%} do vídeo. Evite efeitos que dependem dele.")
    if d["mais_de_uma_pessoa"]:
        diga("ATENÇÃO: há mais de uma pessoa no vídeo. Os efeitos seguem o maior rosto.")
    if "lado_livre" in d:
        diga(f"Espaço livre para painéis: {d['lado_livre']}.")
    diga(f"Recados de edição encontrados: {len(t['recados'])}.")
    for g in d["gestos"]:
        ex = {"dedos": f"{g.get('quantos')} dedos" + (", um de cada vez" if g.get("um_a_um") else ", todos juntos"), "traco": "desenho no ar", "palma": "palma aberta", "troca": f"palma aberta que passa para a outra mão em {g.get('troca')}"}[g["gesto"]]
        diga(f"Gesto [{g['gesto']}] {g['ini']}-{g['fim']} s, mão {g['mao']}: {ex}. Fala: \"{g['fala'][:90]}\"")
    if not d["gestos"]:
        diga("Nenhum gesto de mão claro: não use objeto, traco nem dedos.")
    diga(f"\nLeia agora: {p / 'transcricao.txt'}")


def _plano(a, barrar=True):
    from nucleo.plano import Plano
    p = Plano(Projeto.achar(a.projeto))
    if p.erros and barrar:
        diga("O plano tem erros. Corrija o plano.json:")
        for i, e in enumerate(p.erros, 1):
            diga(f"{i}. {e}")
        sys.exit(1)
    return p


def plano(a):
    p = _plano(a)
    diga(p.tabela())
    if p.avisos:
        diga("\nPara você (Claude) melhorar antes de mostrar:")
        for x in dict.fromkeys(p.avisos):
            diga(f"- {x}")


def _tomada():
    """Na bateria o Windows segura a placa de vídeo e o processador, e o trabalho demora várias vezes mais."""
    import ctypes
    b = (ctypes.c_ubyte * 12)()
    if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(b)) and b[0] == 0:
        diga(f"ATENÇÃO: o notebook está fora da tomada (bateria em {b[2]}%). Na bateria o Windows deixa o computador mais lento, "
             "e o vídeo pode demorar várias vezes mais. Ligue na tomada; não precisa parar nada.")


def previa(a):
    from nucleo import montagem
    p = _plano(a)
    _tomada()
    v = montagem.previa(p, a.em, a.segundos)
    from nucleo.revisao import revisar
    r = revisar(p, "previa.mp4", com_fala=False)
    _relata(r)
    diga(f"\nPrévia pronta: {v}")


def montar(a):
    from nucleo import montagem
    p = _plano(a)
    _tomada()
    diga(f"Tempo estimado do zero: {duracao_texto(p.estimar())}. O que já está pronto não é refeito, e se parar no meio é só rodar de novo.")
    diga(f"\nVídeo montado: {montagem.montar(p)}\nAgora rode \"revisar\".")


def _relata(r):
    if r["problemas"]:
        diga("\nPROBLEMAS (corrija antes de entregar):")
        [diga(f"- {x}") for x in r["problemas"]]
    if r["avisos"]:
        diga("\nCONFIRA:")
        [diga(f"- {x}") for x in r["avisos"]]
    if not r["problemas"] and not r["avisos"]:
        diga("\nNenhum problema na checagem automática.")
    diga("\nAbra e olhe cada folha de contato:")
    [diga(f"- {x}") for x in r["folhas"]]


def revisar(a):
    from nucleo.revisao import revisar as rv
    _relata(rv(_plano(a), com_fala=not a.sem_fala))


def entregar(a):
    p = Projeto.achar(a.projeto)
    v, r = p / "montado.mp4", ler(p / "revisao" / "relatorio.json")
    if not v.exists():
        raise Problema("ainda não há vídeo montado.", 'rode "montar" e "revisar" primeiro.')
    if not r or r["video"] != digital(v):
        raise Problema("esta versão do vídeo ainda não foi revisada.", 'rode "revisar" e olhe as folhas de contato.')
    if r["problemas"] and not a.mesmo_assim:
        raise Problema(f"a revisão achou {len(r['problemas'])} problema(s) sem correção.", 'corrija o plano, monte e revise de novo. Se a pessoa aceitar assim, use --mesmo-assim.')
    o = Path(p.dados["video"])
    alvo, i = o.with_name(f"{o.stem}-editado.mp4"), 2
    while alvo.exists():
        if filecmp.cmp(alvo, v, shallow=False):   # já entregue: não faz outra cópia
            break
        alvo, i = o.with_name(f"{o.stem}-editado-{i}.mp4"), i + 1
    if not alvo.exists():
        shutil.copyfile(v, alvo)
    n = ler(p / "montado.json")
    diga(f"Vídeo pronto: {alvo}\nDuração {relogio((n['n1'] - n['n0']) / FPS)}, {p.W}x{p.H}, {alvo.stat().st_size / 1e6:.0f} MB. O original não foi alterado.")
    diga(f"Os arquivos de trabalho ficam em {p.pasta}. Guarde essa pasta enquanto quiser fazer ajustes; depois pode apagar.")


def conferir(a):
    """Prova que cada peça instalada abre e funciona neste computador."""
    import tempfile
    import numpy as np
    from nucleo import animacoes, estilo as es, fala, medir, video
    from types import SimpleNamespace as S
    im = np.full((360, 640, 3), 120, np.uint8)
    diga("  vídeo...")
    from nucleo.comum import ffmpeg
    ffmpeg("-f", "lavfi", "-i", "color=c=blue:s=64x64:d=0.2", "-f", "null", "-")
    diga("  rosto, mãos e corpo...")
    medir.detector_rosto(640, 360).detect(im)
    from nucleo import marcos
    for d in marcos._detectores("rmc").values():
        d.detect_for_video(medir.imagem_mp(im), 0)
        d.close()
    marcos.ligacoes()
    diga("  leitor de fala...")
    som = (np.random.default_rng(1).standard_normal(16000 * 2) * .01).astype(np.float32)
    fala.ouvir(som)
    if completo():
        diga("  recorte da pessoa na placa de vídeo...")
        from PIL import Image
        from nucleo.recorte import carregar_ben2
        m, torch = carregar_ben2()
        with torch.no_grad():
            m.inference(Image.fromarray(im))
        del m
        torch.cuda.empty_cache()
        from transformers import AutoModelForDepthEstimation
        from nucleo.comum import modelo
        AutoModelForDepthEstimation.from_pretrained(str(modelo("profundidade")), local_files_only=True)
    else:
        diga("  recorte leve...")
        import mediapipe as mp
        from nucleo.comum import modelo
        v = mp.tasks.vision
        v.ImageSegmenter.create_from_options(v.ImageSegmenterOptions(base_options=mp.tasks.BaseOptions(model_asset_buffer=modelo("recorte_leve.tflite").read_bytes()), output_confidence_masks=True)).close()
    diga("  animações...")
    with tempfile.TemporaryDirectory(prefix="editar-video-") as t:
        e = {**es.PADRAO, "nome": "Teste", "profissao": "ação"}
        falso = type("Falso", (S,), {"__truediv__": lambda s, n: s.pasta / n})
        p = S(proj=falso(W=640, H=360, pasta=Path(t)), estilo=e, cores=es.paleta(e))
        x = {"tipo": "nome", "i": 0, "n0": 0, "n1": 12, "nome": "Teste", "profissao": "ação"}
        animacoes._fazer(p, x)
    diga("Tudo abriu e funcionou.")


def main():
    class Comandos(argparse.ArgumentParser):
        def error(self, message):
            print(f"PROBLEMA: não entendi o comando: {' '.join(sys.argv[1:]) or 'faltou dizer qual'}.\nO QUE FAZER: use um destes: diagnostico, instalar, lista, estilo, analisar, plano, previa, montar, revisar, entregar, conferir.")
            sys.exit(2)

    ap = Comandos(prog="ev", add_help=True, description="Edita vídeos de fala para a câmera.")
    s = ap.add_subparsers(dest="comando", required=True)
    s.add_parser("lista").set_defaults(f=lista)
    q = s.add_parser("estilo")
    q.set_defaults(f=estilo)
    for k in ("principal", "destaque", "neon", "fonte", "logo", "nome", "profissao"):
        q.add_argument(f"--{k}")
    q.add_argument("--padrao", action="store_true", help="volta às cores e à fonte originais")
    q = s.add_parser("analisar")
    q.add_argument("video")
    q.add_argument("--vertical", action="store_true", help="saída 9:16 para Reels, Shorts e TikTok")
    q.add_argument("--recado", help='palavras-chave do recado, separadas por |: "recado de edição|fim do recado"')
    q.set_defaults(f=analisar)
    for nome, f in (("plano", plano), ("previa", previa), ("montar", montar), ("revisar", revisar), ("entregar", entregar)):
        q = s.add_parser(nome)
        q.add_argument("projeto", help="a pasta -edicao ou o próprio vídeo")
        q.set_defaults(f=f)
        if nome == "previa":
            q.add_argument("--em", type=float, help="segundo do vídeo editado onde a prévia começa")
            q.add_argument("--segundos", type=float, default=12)
        if nome == "revisar":
            q.add_argument("--sem-fala", action="store_true")
        if nome == "entregar":
            q.add_argument("--mesmo-assim", action="store_true")
    s.add_parser("conferir").set_defaults(f=conferir)
    a = ap.parse_args()
    # avisos internos das bibliotecas vão para um arquivo: na tela fica só o que interessa à pessoa
    casa().mkdir(parents=True, exist_ok=True)
    registro = open(casa() / "registro.txt", "w", encoding="utf-8", errors="replace")
    os.dup2(registro.fileno(), 2)
    try:
        a.f(a)
    except Problema as p:
        diga(f"PROBLEMA: {p.oque}\nO QUE FAZER: {p.fazer}")
        sys.exit(2)
    except KeyboardInterrupt:
        diga("Parado. Rode o mesmo comando para continuar de onde parou.")
        sys.exit(130)
    except MemoryError:
        diga("PROBLEMA: faltou memória no computador.\nO QUE FAZER: feche outros programas, como o navegador, e rode de novo.")
        sys.exit(2)
    except Exception as x:
        reg = casa() / "erro.log"
        reg.parent.mkdir(parents=True, exist_ok=True)
        reg.write_text(traceback.format_exc(), encoding="utf-8")
        memoria = "out of memory" in str(x).lower()
        diga(f"PROBLEMA: {'a placa de vídeo ficou sem memória' if memoria else f'algo inesperado aconteceu ({type(x).__name__}: {str(x)[:200]})'}.")
        diga(f"O QUE FAZER: {'feche jogos e outros programas que usam a placa e rode de novo.' if memoria else f'rode de novo. Se repetir, veja references/problemas.md. Detalhes em {reg}'}")
        sys.exit(2)


if __name__ == "__main__":
    main()
