"""Confere o plano antes de gastar processamento e mostra a tabela para a pessoa aprovar."""
import difflib
import re
from pathlib import Path

from . import estilo
from .camera import Camera, escolher_lado, zona
from .catalogo import MOTOR, E, disponivel
from .comum import FPS, Problema, casa, completo, duracao_texto, ler, relogio
from .fala import limpo
from .medir import medir, rosto_por_quadro
from .tempo import Tempo

# campo: (obrigatório, tipo, tamanho máximo do texto)
CAMPOS = {
    "legenda": {}, "nome": {"nome": (0, str, 28), "profissao": (0, str, 44)},
    "frase": {"texto": (1, str, 48), "antes": (0, str, 32)},
    "lista": {"titulo": (0, str, 26), "itens": (1, list, (2, 5))},
    "numero": {"valor": (1, float, 0), "antes": (0, str, 4), "depois": (0, str, 6), "rotulo": (0, str, 44), "casas": (0, int, 0), "de_valor": (0, float, 0), "em": (0, int, 0)},
    "grafico": {"titulo": (0, str, 28), "itens": (1, list, (2, 7)), "unidade": (0, str, 4), "forma": (0, str, 8)},
    "medidor": {"valor": (1, float, 0), "rotulo": (0, str, 40), "em": (0, int, 0)},
    "comparacao": {"errado": (1, dict, 0), "certo": (1, dict, 0), "em_errado": (0, int, 0), "em_certo": (0, int, 0)},
    "capitulo": {"numero": (0, int, 0), "total": (0, int, 0), "titulo": (1, str, 26), "subtitulo": (0, str, 44)},
    "etapas": {"titulo": (0, str, 34), "itens": (1, list, (3, 6))},
    "digitando": {"texto": (1, str, 70), "titulo": (0, str, 30)},
    "paineis": {"titulo": (0, str, 34), "itens": (1, list, (3, 6))},
    "cta": {"titulo": (0, str, 26), "itens": (1, list, (1, 4))},
    "encerramento": {"texto": (1, str, 34), "linha": (0, str, 48)},
    "foto": {"imagem": (1, str, 0), "legenda": (0, str, 44)},
    "seguindo": {"zoom": (0, float, 0)}, "rosto": {}, "celular": {}, "malha": {}, "foco": {}, "aneis": {},
    "pontos": {"alvo": (0, str, 6)},
    "objeto": {"mao": (0, str, 8), "troca": (0, float, 0), "imagem": (0, str, 0)},
    "traco": {"mao": (0, str, 8)}, "dedos": {"mao": (0, str, 8)},
    "presos": {"itens": (1, list, (1, 4))},
    "atras": {"texto": (1, str, 16)}, "contorno": {"imagem": (0, str, 0)},
}
ITEM = {"lista": {"texto": 24, "detalhe": 32, "icone": 0, "em": -1}, "grafico": {"rotulo": 12, "valor": -2, "em": -1}, "etapas": {"texto": 24, "em": -1, "icone": 0}, "paineis": {"texto": 24, "valor": 9, "icone": 0, "em": -1},
        "cta": {"tipo": 0, "texto": 26, "em": -1}, "presos": {"texto": 22, "valor": 9, "onde": 0, "em": -1}}
COMUNS = {"tipo", "de", "ate", "ini", "fim", "lado", "motivo", "som"}
ICONES = {"alvo", "balao", "calendario", "camera", "carrinho", "casa", "check", "coracao", "dinheiro", "doc", "engrenagem", "escudo", "estrela", "foguete", "grafico", "ideia", "link", "lupa", "microfone", "pasta", "peca", "pessoa", "pessoas", "play", "presente", "raio", "relogio", "sino", "som", "tela", "telefone", "tesoura", "varinha", "x"}
CTAS = {"link", "like", "inscrever", "comentar", "sino", "compartilhar", "seguir", "salvar"}
ONDE = {"ombro_esquerdo", "ombro_direito", "mao_esquerda", "mao_direita"}
IMAGENS = {".png", ".jpg", ".jpeg", ".webp"}


class Plano:
    """Plano já conferido: tempo de cada efeito, câmera e avisos."""

    def __init__(self, proj):
        self.proj, self.erros, self.avisos = proj, [], []
        self.bruto = ler(proj / "plano.json")
        if self.bruto is None:
            raise Problema("o plano da edição ainda não foi escrito.", "crie o arquivo plano.json na pasta do projeto, como explica references/plano.md.")
        self.transc = ler(proj / "transcricao.json")
        self.analise = ler(proj / "analise.json", {"gestos": []})
        self.estilo = {**estilo.carregar(), **{k: v for k, v in self.bruto.get("estilo", {}).items() if v}}
        self.cores = estilo.paleta(self.estilo)
        self.tempo = Tempo(proj, self.transc, self.bruto)
        self.correcoes = {int(k): v for k, v in self.bruto.get("correcoes", {}).items()}
        self.rosto = rosto_por_quadro(proj)
        self.efeitos = [x for i, e in enumerate(self.bruto.get("efeitos", [])) if (x := self._efeito(i, dict(e)))]
        self.efeitos.sort(key=lambda e: e["n0"])
        self._sobreposicao()
        for e in self.efeitos:   # o que está na tela no fim do vídeo fica até o último quadro, sem sair no meio do respiro
            if e["tipo"] not in ("legenda", "seguindo") and E[e["tipo"]]["lugar"] != "cheia" and self.tempo.quadros - e["n1"] <= 24 and not any(o is not e and o["n0"] >= e["n1"] - 2 for o in self.efeitos):
                e["n1"], e["fica"] = self.tempo.quadros, True
        ant, maos = None, medir(proj)["maos"]
        for e in self.efeitos:
            if E[e["tipo"]]["lugar"] == "lado":
                ant = e["lado"] = escolher_lado(self.rosto, self.tempo, e, proj.bw, ant, maos)
        self.camera = Camera(proj, self.tempo, self.rosto, self.efeitos)
        for e in self.efeitos:
            if E[e["tipo"]]["lugar"] == "lado":
                e["zona"] = zona(self.camera, e, any(o["tipo"] in ("legenda", "nome") and o["n0"] < e["n1"] and o["n1"] > e["n0"] for o in self.efeitos))
                if proj.H > proj.W and e["zona"]["h"] < 330 and not any(o["tipo"] == "nome" and o["n0"] < e["n1"] and o["n1"] > e["n0"] for o in self.efeitos):
                    e["zona"], e["cala_legenda"] = zona(self.camera, e, False), True   # em pé e sem espaço: a legenda dá lugar ao painel
                k = min(e["zona"]["w"] / (920 if proj.H > proj.W and e["tipo"] == "frase" else 680), e["zona"]["h"] / self._altura(e))
                if e["zona"]["w"] >= 440 and e["zona"]["h"] >= 200 and k < .6:
                    self.erros.append(f"{self._q(e)}: o texto ficaria pequeno demais no espaço ao lado do rosto. Use menos itens ou uma animação de tela cheia (paineis, etapas, comparacao).")
                elif e["zona"]["w"] < 440 or e["zona"]["h"] < 200:
                    self.erros.append(f"{self._q(e)}: não há espaço livre ao lado do rosto. Use uma animação de tela cheia (comparacao, etapas, paineis) ou uma legenda.")
        self._ritmo()
        self.fundo = self.bruto.get("fundo_azul", "efeitos" if completo() else "nunca")
        if self.fundo not in ("efeitos", "sempre", "nunca"):
            self.erros.append('fundo_azul: use "efeitos", "sempre" ou "nunca".')
        if self.fundo != "nunca" and not completo():
            self.avisos.append("O fundo azul precisa do modo completo. Neste computador o fundo fica natural, só um pouco mais escuro nos efeitos.")
            self.fundo = "nunca"
        self.fontes = estilo.fontes(self.estilo)
        self.azuis = self._trechos_azuis()

    @staticmethod
    def _altura(e):
        """Altura do painel no desenho original, para saber o quanto ele vai encolher."""
        t, n = e["tipo"], len(e.get("itens", []))
        if t == "frase":
            f = 96 if len(e["texto"]) > 26 else 128
            return 56 + (50 if e.get("antes") else 0) + min(430, f * 1.02 * -(-len(e["texto"]) * f * .5 // 680))
        return {"lista": (112 if e.get("titulo") else 0) + n * (166 if n < 4 else 148 if n < 5 else 132), "cta": (110 if e.get("titulo") else 0) + n * (172 if n < 4 else 150),
                "numero": 470 if e.get("rotulo") else 390, "grafico": 560 if e.get("titulo") else 480, "medidor": 610 if e.get("rotulo") else 530}[t]

    def _trechos_azuis(self):
        """Onde o fundo fica na cor da pessoa. Trechos quase colados viram um só, para o fundo não piscar."""
        if self.fundo == "nunca":
            return []
        if self.fundo == "sempre":
            return [(-60, self.tempo.quadros + 60)]
        out = []
        for e in self.efeitos:
            if E[e["tipo"]]["lugar"] in ("lado", "pessoa", "fundo"):
                if out and e["n0"] - out[-1][1] <= 40:
                    out[-1][1] = max(out[-1][1], e["n1"])
                else:
                    out.append([e["n0"], e["n1"]])
        for q in out:   # encostado em uma tela cheia, o fundo muda escondido atrás dela
            for c in self.efeitos:
                if E[c["tipo"]]["lugar"] == "cheia":
                    if -2 <= q[0] - c["n1"] <= 20:
                        q[0] = c["n1"] - 9
                    if -2 <= c["n0"] - q[1] <= 20:
                        q[1] = c["n0"] + 9
        return [(a, b + 60 if b >= self.tempo.quadros else b) for a, b in out]

    def azul(self, n) -> float:
        """Força do fundo colorido no quadro n, de 0 a 1."""
        m = max((min(n - a + 1, b - n) for a, b in self.azuis), default=0) / 8
        m = min(1.0, max(0.0, m))
        return m * m * (3 - 2 * m)

    def _q(self, e):
        return f"efeito {e['i'] + 1} ({e['tipo']}, {relogio(e['n0'] / FPS)})"

    def _efeito(self, i, e):
        t = e.get("tipo")
        onde = f"efeito {i + 1} ({t})"
        if t not in E:
            perto = difflib.get_close_matches(str(t), list(E), 1)
            self.erros.append(f"efeito {i + 1}: o tipo \"{t}\" não existe." + (f" Você quis dizer \"{perto[0]}\"?" if perto else ""))
            return None
        if not disponivel(t, completo()):
            troca = {"aneis": "rosto", "atras": "frase", "contorno": "foco"}[t]
            self.erros.append(f"{onde}: só funciona no modo completo. No modo leve, use \"{troca}\".")
            return None
        if E[t].get("so_deitado") and self.proj.vertical:
            self.erros.append(f"{onde}: este efeito mostra um vídeo deitado virando vertical, e a saída já é vertical. Tire do plano.")
            return None
        if E[t].get("rosto") and not len(self.rosto):
            self.erros.append(f"{onde}: não encontrei rosto no vídeo, e este efeito depende dele.")
            return None
        for k in list(e):
            if k not in COMUNS and k not in CAMPOS[t]:
                self.erros.append(f"{onde}: o campo \"{k}\" não existe. Campos aceitos: {', '.join(CAMPOS[t]) or 'só de/ate'}.")
        for k, (obr, tipo, lim) in CAMPOS[t].items():
            v = e.get(k)
            if v is None:
                if obr:
                    self.erros.append(f"{onde}: falta o campo \"{k}\".")
                continue
            if tipo in (float, int) and not isinstance(v, (int, float)):
                self.erros.append(f"{onde}: \"{k}\" precisa ser um número.")
            elif tipo not in (float, int) and not isinstance(v, tipo):
                self.erros.append(f"{onde}: \"{k}\" está em um formato errado.")
            elif tipo is str and lim and len(v.replace("*", "")) > lim:
                self.erros.append(f"{onde}: \"{k}\" tem {len(v)} letras e o máximo é {lim}. Texto curto se lê melhor: \"{v}\"")
            elif tipo is list and not lim[0] <= len(v) <= lim[1]:
                self.erros.append(f"{onde}: \"{k}\" precisa ter de {lim[0]} a {lim[1]} itens e tem {len(v)}.")
        if any(x.startswith(onde) for x in self.erros):
            return None
        try:
            self._tempos(t, e, onde)
        except Problema as p:
            self.erros.append(f"{onde}: {p.oque} {p.fazer}")
            return None
        except (KeyError, TypeError, ValueError):
            self.erros.append(f"{onde}: marque o começo e o fim com \"de\" e \"ate\" (número da palavra) ou \"ini\" e \"fim\" (segundos do original).")
            return None
        e["i"] = i
        ok = self._itens(t, e, onde) and self._gesto(t, e, onde) and self._imagem(t, e, onde)
        return e if ok else None

    def _tempos(self, t, e, onde):
        T = self.tempo
        if "ini" in e:
            a, b = T.proximo(float(e["ini"])), T.proximo(float(e["fim"]))
        else:
            a, b = T.palavra(e["de"]), T.palavra(e["ate"], "fim")
            if t == "legenda":
                a, b = a - .12, b + .15
            elif E[t]["lugar"] == "cheia":
                a, b = a - .2, b + .12
            else:
                a, b = a - .3, b + .3
        minimo, maximo = E[t]["dur"]
        if b - a < minimo:
            falta = minimo - (b - a)
            b = min(T.dur, b + falta)
            a = max(0, min(a, b - minimo))
        a, b = max(0, a), min(T.dur, b)
        if b - a > maximo + .5:
            self.avisos.append(f"{onde} dura {b - a:.0f} s. O recomendado é até {maximo:.0f} s.")
        if t == "encerramento" and T.dur - b < 1.2:
            b = T.dur
        e["n0"], e["n1"] = round(a * FPS), round(b * FPS)
        if e["n1"] - e["n0"] < 12:
            raise Problema("o efeito ficou curto demais.", "marque um trecho maior da fala.")

    def _cue(self, e, i, padrao):
        """Palavra -> segundos desde o começo do efeito."""
        if i is None:
            return padrao
        s = self.tempo.palavra(i) - e["n0"] / FPS
        dur = (e["n1"] - e["n0"]) / FPS
        if not -.4 <= s <= dur:
            raise Problema(f"a palavra {i} fica fora do trecho do efeito.", "ajuste \"de\"/\"ate\" ou o \"em\" do item.")
        return max(.12, min(s, dur - {"cta": 1.2, "grafico": 1.0}.get(e["tipo"], .7)))   # dá tempo de ver o item aceso

    def _itens(self, t, e, onde):
        dur = (e["n1"] - e["n0"]) / FPS
        antes = len(self.erros)
        try:
            for j, it in enumerate(e.get("itens", []) if t in ITEM else []):
                if isinstance(it, str):
                    it = e["itens"][j] = {"texto": it}
                for k, v in it.items():
                    if k not in ITEM[t]:
                        self.erros.append(f"{onde}, item {j + 1}: o campo \"{k}\" não existe. Aceitos: {', '.join(ITEM[t])}.")
                    elif ITEM[t][k] > 0 and len(str(v)) > ITEM[t][k]:
                        self.erros.append(f"{onde}, item {j + 1}: \"{v}\" tem {len(str(v))} letras e o máximo é {ITEM[t][k]}.")
                nome = "rotulo" if t == "grafico" else "tipo" if t == "cta" else "texto"
                if not it.get(nome):
                    self.erros.append(f"{onde}, item {j + 1}: falta \"{nome}\".")
                if t == "grafico" and not isinstance(it.get("valor"), (int, float)):
                    self.erros.append(f"{onde}, item {j + 1}: \"valor\" precisa ser um número.")
                if it.get("icone") and it["icone"] not in ICONES:
                    perto = difflib.get_close_matches(it["icone"], ICONES, 1, .75)
                    self.avisos.append(f"{onde}: não existe o ícone \"{it['icone']}\"; usei \"{perto[0] if perto else 'estrela'}\".")
                    it["icone"] = perto[0] if perto else "estrela"
                if t == "cta" and it.get("tipo") not in CTAS:
                    self.erros.append(f"{onde}, item {j + 1}: tipo deve ser {', '.join(sorted(CTAS))}.")
                if t == "presos" and it.get("onde") not in ONDE:
                    self.erros.append(f"{onde}, item {j + 1}: \"onde\" deve ser {', '.join(sorted(ONDE))}.")
                n = max(1, len(e["itens"]))
                it["t"] = self._cue(e, it.get("em"), .45 + j * min(.32, (dur - 1.9) / n) if t == "grafico" else .3 + j * min(1.5 if t == "etapas" else .6, max(.25, (dur - 1.6) / n)))
            tt = [it["t"] for it in e.get("itens", []) if isinstance(it, dict) and "t" in it]
            if tt != sorted(tt):
                self.erros.append(f"{onde}: os itens precisam estar na ordem em que são falados.")
            if t in ("numero", "medidor"):
                e["t"] = self._cue(e, e.get("em"), .35)
            if t == "medidor" and not 0 <= e["valor"] <= 100:
                self.erros.append(f"{onde}: o medidor vai de 0 a 100.")
            if t == "comparacao":
                for lado in ("errado", "certo"):
                    x = e[lado]
                    if not x.get("titulo") or len(x["titulo"]) > 20 or len(x.get("itens", [])) > 4 or any(len(str(q)) > 30 for q in x.get("itens", [])):
                        self.erros.append(f"{onde}: \"{lado}\" precisa de um título de até 20 letras e no máximo 4 itens de até 30 letras.")
                e["t_errado"], e["t_certo"] = self._cue(e, e.get("em_errado"), .25), self._cue(e, e.get("em_certo"), max(1.0, dur * .45))
        except Problema as p:
            self.erros.append(f"{onde}: {p.oque} {p.fazer}")
        if t == "legenda":
            e["palavras"] = [{"p": self.correcoes.get(w["i"], w["p"]), "s": w["s"] - e["n0"] / FPS, "e": w["e"] - e["n0"] / FPS} for w in self.tempo.ditas() if w["s"] >= e["n0"] / FPS - .05 and w["s"] < e["n1"] / FPS - .1]
        if t == "nome":
            e["nome"], e["profissao"] = e.get("nome") or self.estilo.get("nome"), e.get("profissao") or self.estilo.get("profissao")
            if not e["nome"]:
                self.erros.append(f"{onde}: não sei o nome da pessoa. Pergunte e guarde com o comando \"estilo --nome\".")
        if t == "pontos" and e.get("alvo", "tudo") not in ("rosto", "maos", "tudo"):
            self.erros.append(f"{onde}: \"alvo\" deve ser rosto, maos ou tudo.")
        if t == "seguindo" and not 1.1 <= e.get("zoom", 1.35) <= 1.8:
            self.erros.append(f"{onde}: \"zoom\" vai de 1.1 a 1.8.")
        return len(self.erros) == antes

    def _gesto(self, t, e, onde):
        tipos = E[t].get("gesto")
        if not tipos:
            return True
        if "ini" not in e:
            self.erros.append(f"{onde}: marque com \"ini\" e \"fim\" em segundos, copiados da lista de gestos da análise.")
            return False
        a, b = float(e["ini"]), float(e["fim"])
        cand = [(min(b, g["fim"]) - max(a, g["ini"]), g) for g in self.analise["gestos"] if g["gesto"] in tipos and (not e.get("mao") or e["mao"] == g["mao"])]
        # a troca de mão ganha da palma simples quando o plano pede troca
        cand = [c for c in cand if c[0] > 0 and not (t == "objeto" and "troca" in e and c[1]["gesto"] != "troca")]
        q = max(cand, key=lambda c: c[0], default=(0, None))
        if q[0] < .55 * (b - a):
            lista = "; ".join(f"{g['ini']}-{g['fim']} s" for g in self.analise["gestos"] if g["gesto"] in tipos)
            self.erros.append(f"{onde}: não vi esse gesto entre {a:.1f} e {b:.1f} s." + (f" Vi em: {lista}." if lista else " Ele não aparece em nenhum ponto do vídeo."))
            return False
        g = q[1]
        e["mao"] = g["mao"]
        if t == "dedos":
            e["subidas"], e["dedos_lista"] = [self.tempo.proximo(x) * FPS for x in g["subidas"]], g["dedos"]
            if not g["um_a_um"]:
                e["subidas"] = [e["n0"] + 5 + 7 * k for k in range(g["quantos"])]
        if t == "objeto" and g["gesto"] == "troca" and a <= float(e.get("troca", g["troca"])) <= b:
            e["troca_n"] = round(self.tempo.proximo(float(e.get("troca", g["troca"]))) * FPS)
        return True

    def _imagem(self, t, e, onde):
        v = e.get("imagem")
        if not v:
            return True
        p = Path(v).expanduser()
        p = p if p.is_absolute() else Path(self.proj.dados["video"]).parent / p
        if not p.exists() or p.suffix.lower() not in IMAGENS:
            self.erros.append(f"{onde}: não achei a imagem {v}. Use um arquivo JPG, PNG ou WEBP ao lado do vídeo ou o caminho completo.")
            return False
        e["imagem"] = str(p)
        return True

    def _sobreposicao(self):
        for canal in ("destaque", "faixa", "camera"):
            es = [e for e in self.efeitos if E[e["tipo"]]["canal"] == canal]
            for a, b in zip(es, es[1:]):
                junta = b["n0"] - a["n1"]
                if junta >= 0:
                    continue
                # encosto pequeno: encurta o primeiro em vez de incomodar
                if junta >= -24 and a["n1"] - a["n0"] + junta >= E[a["tipo"]]["dur"][0] * FPS * .8:
                    a["n1"] = b["n0"]
                else:
                    self.erros.append(f"{self._q(a)} e {self._q(b)} aparecem ao mesmo tempo. Deixe um destaque por vez.")
        cheias = [e for e in self.efeitos if E[e["tipo"]]["lugar"] == "cheia"]
        for e in self.efeitos:
            if E[e["tipo"]]["canal"] != "destaque" and any(c["n0"] < e["n1"] - 6 and c["n1"] > e["n0"] + 6 for c in cheias) and e["tipo"] in ("nome", "seguindo"):
                self.erros.append(f"{self._q(e)}: some atrás de uma animação de tela cheia. Mude o trecho.")

    def _ritmo(self):
        dur, des = self.tempo.dur, [e for e in self.efeitos if E[e["tipo"]]["canal"] == "destaque"]
        cob = sum(e["n1"] - e["n0"] for e in des) / FPS / max(dur, 1)
        if cob > .75 and dur > 20:
            self.avisos.append(f"Os efeitos ocupam {cob:.0%} do vídeo. Deixe trechos só com você falando: o efeito chama mais atenção quando não aparece o tempo todo.")
        for a, b in zip(des, des[1:]):
            if b["tipo"] == a["tipo"] and a["tipo"] not in ("lista", "frase", "capitulo", "traco", "dedos", "foto") and b["n0"] - a["n1"] < 25 * FPS:
                self.avisos.append(f"{self._q(b)} repete o tipo do efeito anterior. Varie.")
        soltos = [des[0]["n0"] / FPS if des else dur] + [(b["n0"] - a["n1"]) / FPS for a, b in zip(des, des[1:])]
        if max(soltos) > 30 and len(des) > 0:
            self.avisos.append(f"Há um trecho de {max(soltos):.0f} s sem nenhum efeito.")
        # números e nomes na tela precisam ter sido ditos
        so = lambda x: re.sub(r"\D", "", x)
        ditos = " ".join(so(w["p"]) for w in self.tempo.ditas())
        for e in self.efeitos:
            for n in re.findall(r"\d+(?:[.,]\d+)*", " ".join(self.textos(e)) if e["tipo"] not in ("legenda", "capitulo") else ""):
                if so(n) not in ditos and int(so(n)) > 12:
                    self.avisos.append(f"{self._q(e)}: o número {n} está na tela, mas não achei na fala. Confira.")

    @staticmethod
    def textos(e) -> list[str]:
        t = e["tipo"]
        if t == "legenda":
            return ["(as próprias palavras)"]
        out = [str(e[k]) for k in ("numero",) if t == "capitulo" and e.get(k)]
        out += [str(e[k]).replace("*", "") for k in ("titulo", "antes", "texto", "nome", "profissao", "subtitulo", "linha", "legenda") if e.get(k) and isinstance(e[k], str) and not (k == "antes" and t == "numero")]
        if t in ("numero", "medidor"):
            v = e["valor"]
            out.append(f"{e.get('antes', '')}{v:g}{e.get('depois', '%' if t == 'medidor' else '')} {e.get('rotulo', '')}".strip())
        for it in e.get("itens", []):
            out.append(" ".join(str(it[k]) for k in ("rotulo", "texto", "valor", "detalhe") if it.get(k) is not None) or it.get("tipo", ""))
        for k in ("errado", "certo"):
            if isinstance(e.get(k), dict):
                out.append(f"{k}: {e[k]['titulo']}" + (f" ({', '.join(e[k].get('itens', []))})" if e[k].get("itens") else ""))
        return out

    # ---------- estimativa ----------
    def quadros_mascara(self, n0=0, n1=None):
        """Quadros finais que precisam do recorte bom e do rápido."""
        n1 = self.tempo.quadros if n1 is None else n1
        boa, rapida, cheio = set(), set(), set()
        for e in self.efeitos:
            m = E[e["tipo"]].get("mascara")
            if m:
                (boa if completo() else rapida).update(range(max(n0, e["n0"]), min(n1, e["n1"])))
            if E[e["tipo"]]["lugar"] == "cheia" and e["tipo"] != "celular":
                cheio.update(range(e["n0"] + 8, e["n1"] - 8))
        for a, b in self.azuis:
            boa.update(range(max(n0, a), min(n1, b)))
        boa -= cheio
        return boa, rapida - boa

    def estimar(self, n0=0, n1=None) -> float:
        r = {"boa": 1.9, "rapida": .06, "anim_base": 16, "anim_seg": 7, "quadro": .075, **(ler(casa() / "ritmo.json") or {})}
        n1 = self.tempo.quadros if n1 is None else n1
        boa, rapida = self.quadros_mascara(n0, n1)
        s = len(boa) * .55 * r["boa"] + len(rapida) * r["rapida"] + (n1 - n0) * r["quadro"]
        for e in self.efeitos:
            if e["tipo"] in MOTOR and e["n0"] < n1 and e["n1"] > n0:
                s += r["anim_base"] + r["anim_seg"] * (e["n1"] - e["n0"]) / FPS
        return s

    def tabela(self) -> str:
        T, ws = self.tempo, self.transc["palavras"]
        ditas = T.ditas()
        out = ["| Tempo | Você fala | Efeito | Texto na tela |", "|---|---|---|---|"]
        for e in self.efeitos:
            fala = " ".join(w["p"] for w in ditas if e["n0"] / FPS <= w["s"] + .15 and w["s"] < e["n1"] / FPS - .1)
            fala = fala if len(fala) <= 74 else fala[:46].rsplit(" ", 1)[0] + " ... " + fala[-22:].split(" ", 1)[-1]
            out.append(f"| {relogio(e['n0'] / FPS)} a {relogio(e['n1'] / FPS)} | {fala} | {E[e['tipo']]['nome']} | {'; '.join(self.textos(e)) or '-'} |".replace("\n", " "))
        out += ["", f"Duração: {relogio(self.proj.quadros / FPS)} na gravação, {relogio(T.dur)} depois dos cortes ({len(T.clipes)} trecho{'s' if len(T.clipes) > 1 else ''})."]
        cs = [(c, c.get("motivo", "corte")) for c in self.bruto.get("cortes", [])] + [(r, "recado de edição") for r in self.bruto.get("recados", self.transc["recados"])]
        if cs:
            out.append("Cortes de fala:")
            for c, m in sorted(cs, key=lambda x: x[0]["de"]):
                tx = " ".join(w["p"] for w in ws[int(c["de"]):int(c["ate"]) + 1])
                out.append(f"- {relogio(ws[int(c['de'])]['ini'])} \"{tx if len(tx) < 90 else tx[:60] + ' ... ' + tx[-24:]}\" ({m})")
        out.append("Pausas longas são encurtadas em todo o vídeo.")
        cor = "azul escuro" if self.estilo["principal"] == estilo.PADRAO["principal"] else "escuro na sua cor"
        fundo = {"efeitos": f"{cor} só nos trechos com efeito", "sempre": f"{cor} no vídeo todo", "nunca": "natural"}[self.fundo]
        if self.cores["principal"] != estilo.PADRAO["principal"]:
            fundo = fundo.replace("azul escuro", "escuro na sua cor")
        out.append(f"Fundo: {fundo}. Formato: {'vertical 9:16' if self.proj.vertical else 'horizontal 16:9'}.")
        out.append(f"Tempo de processamento neste computador: {duracao_texto(self.estimar())}.")
        return "\n".join(out)
