"""Todos os efeitos: nome simples, o que cada um precisa e onde aparece na tela.

canal: 'destaque' (só um por vez), 'faixa' (parte de baixo) ou 'camera' (combina com os outros).
modos: 'todos' ou 'completo'. mascara: 'boa' (BEN2), 'rapida' (serve a do modo leve) ou None.
"""

E = {
    # animações
    "legenda": dict(nome="Legenda palavra por palavra", oque="as palavras aparecem embaixo no momento em que são ditas", canal="faixa", lugar="faixa", dur=(.8, 600)),
    "nome": dict(nome="Nome e profissão", oque="seu nome e o que você faz, no canto de baixo", canal="faixa", lugar="faixa", dur=(2.2, 8)),
    "frase": dict(nome="Frase de impacto", oque="a frase principal grande, ao seu lado", canal="destaque", lugar="lado", dur=(1.6, 9)),
    "lista": dict(nome="Lista que acende", oque="cada item entra e acende quando você fala dele", canal="destaque", lugar="lado", dur=(2.5, 40)),
    "numero": dict(nome="Número grande", oque="um número que conta até o valor que você disse", canal="destaque", lugar="lado", dur=(1.8, 10)),
    "grafico": dict(nome="Gráfico", oque="barras ou linha crescendo com os seus valores", canal="destaque", lugar="lado", dur=(2.5, 15)),
    "medidor": dict(nome="Medidor", oque="um ponteiro circular que enche até a porcentagem", canal="destaque", lugar="lado", dur=(2, 10)),
    "comparacao": dict(nome="Certo e errado", oque="dois painéis lado a lado, em tela cheia", canal="destaque", lugar="cheia", dur=(3, 20)),
    "capitulo": dict(nome="Abertura de capítulo", oque="número gigante com anel, em tela cheia", canal="destaque", lugar="cheia", dur=(1.6, 5)),
    "etapas": dict(nome="Etapas", oque="linha do tempo que avança a cada passo, em tela cheia", canal="destaque", lugar="cheia", dur=(3, 40)),
    "digitando": dict(nome="Texto sendo digitado", oque="um campo onde o texto é digitado, em tela cheia", canal="destaque", lugar="cheia", dur=(2, 12)),
    "paineis": dict(nome="Painéis em 3D", oque="cartões que vêm do fundo, em tela cheia", canal="destaque", lugar="cheia", dur=(2.5, 20)),
    "cta": dict(nome="Chamada para ação", oque="link, like, inscrição ou comentário, ao seu lado", canal="destaque", lugar="lado", dur=(2, 20)),
    "encerramento": dict(nome="Encerramento", oque="tela final com seu nome ou logo", canal="destaque", lugar="cheia", dur=(2, 8)),
    "foto": dict(nome="Foto em 3D", oque="uma foto sua ganha profundidade e movimento de câmera", canal="destaque", lugar="cheia", dur=(2, 12)),
    # presos à pessoa
    "seguindo": dict(nome="Câmera que segue o rosto", oque="um zoom suave que acompanha você", canal="camera", lugar="camera", dur=(1.5, 60), rosto=True),
    "rosto": dict(nome="Rosto destacado", oque="cantoneiras e cinco pontos de luz em volta do rosto", canal="destaque", lugar="pessoa", dur=(1.5, 12), rosto=True),
    "celular": dict(nome="Horizontal vira vertical", oque="o vídeo se fecha dentro de um celular sem perder você de vista", canal="destaque", lugar="cheia", dur=(2.5, 12), rosto=True, so_deitado=True),
    "pontos": dict(nome="Pontos de luz", oque="pontos e linhas neon no rosto e nas mãos", canal="destaque", lugar="pessoa", dur=(1.2, 12), rosto=True),
    "malha": dict(nome="Malha completa", oque="uma rede neon no rosto, nas mãos e no corpo", canal="destaque", lugar="pessoa", dur=(1.2, 12), rosto=True),
    "objeto": dict(nome="Objeto na mão", oque="um objeto flutua na sua palma e pode pular para a outra mão", canal="destaque", lugar="pessoa", dur=(1.2, 15), gesto=("palma", "troca")),
    "traco": dict(nome="Desenho no ar", oque="um traço de luz segue a ponta do seu dedo", canal="destaque", lugar="pessoa", dur=(1, 15), gesto=("traco",)),
    "dedos": dict(nome="Números nos dedos", oque="um número surge em cima de cada dedo que você levanta", canal="destaque", lugar="pessoa", dur=(1, 15), gesto=("dedos",)),
    "presos": dict(nome="Painéis presos ao corpo", oque="etiquetas ligadas aos seus ombros ou mãos, que se movem com você", canal="destaque", lugar="pessoa", dur=(2, 20), rosto=True),
    "foco": dict(nome="Foco em você", oque="o fundo escurece e só você fica iluminado", canal="destaque", lugar="pessoa", dur=(1.2, 20), rosto=True, mascara="rapida"),
    "aneis": dict(nome="Anéis de luz atrás de você", oque="anéis e arcos giram atrás de você", canal="destaque", lugar="fundo", dur=(1.5, 12), rosto=True, mascara="boa", modo="completo"),
    "atras": dict(nome="Texto atrás de você", oque="uma palavra gigante surge atrás de você", canal="destaque", lugar="fundo", dur=(1.4, 8), rosto=True, mascara="boa", modo="completo"),
    "contorno": dict(nome="Troca de fundo", oque="o fundo some e um contorno neon desenha a sua silhueta", canal="destaque", lugar="fundo", dur=(2, 15), rosto=True, mascara="boa", modo="completo"),
}
MOTOR = {k for k, v in E.items() if k in ("legenda", "nome", "frase", "lista", "numero", "grafico", "medidor", "comparacao", "capitulo", "etapas", "digitando", "paineis", "cta", "encerramento")}


def disponivel(tipo: str, completo: bool) -> bool:
    return completo or E[tipo].get("modo") != "completo"


def texto_lista(completo: bool) -> str:
    out = ["Modo completo: todos os efeitos abaixo." if completo else "Modo leve (sem placa NVIDIA): os marcados com * não estão disponíveis neste computador.", ""]
    grupos = [("Animações com texto e números", [k for k in E if k in MOTOR]), ("Efeitos presos a você", [k for k in E if k not in MOTOR and k != "foto"]), ("Com uma foto sua", ["foto"])]
    for g, ks in grupos:
        out.append(g)
        for k in ks:
            falta = "" if disponivel(k, completo) else " *"
            pede = {"objeto": " Precisa da palma aberta.", "traco": " Precisa desenhar no ar com o indicador.", "dedos": " Precisa contar nos dedos."}.get(k, "")
            out.append(f"  {E[k]['nome']}{falta}: {E[k]['oque']}.{pede} [{k}]")
        out.append("")
    out.append("Sempre incluídos: corte de silêncios, erros e repetições, recado de edição falado, sons discretos e volume ajustado.")
    return "\n".join(out)
