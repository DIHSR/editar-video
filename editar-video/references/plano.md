# Formato do plano.json

O plano fica na pasta do projeto (`<nome>-edicao/plano.json`), em UTF-8. Rode `plano` depois de cada mudança: ele confere tudo e explica cada erro.

## Exemplo completo

```json
{
  "fundo_azul": "efeitos",
  "pausa_maxima": 0.45,
  "cortes": [
    {"de": 12, "ate": 19, "motivo": "frase repetida"}
  ],
  "cortes_tempo": [{"ini": 0, "fim": 1.8}],
  "correcoes": {"45": "Shopify"},
  "efeitos": [
    {"tipo": "legenda", "de": 0, "ate": 11},
    {"tipo": "nome", "de": 20, "ate": 27},
    {"tipo": "lista", "titulo": "Você precisa de", "de": 30, "ate": 52, "itens": [
      {"texto": "Um produto", "icone": "presente", "em": 33},
      {"texto": "Uma oferta", "icone": "dinheiro", "em": 40},
      {"texto": "Um canal", "icone": "telefone", "em": 47}
    ]},
    {"tipo": "dedos", "ini": 49.3, "fim": 55.6},
    {"tipo": "cta", "de": 120, "ate": 131, "itens": [{"tipo": "link", "texto": "Link na descrição", "em": 125}]}
  ]
}
```

## Campos gerais

| Campo | Padrão | Para que serve |
|---|---|---|
| `fundo_azul` | `"efeitos"` | fundo na cor da pessoa: `"efeitos"` (só nos trechos com efeito), `"sempre"` (vídeo todo, bem mais lento) ou `"nunca"`. No modo leve é sempre `"nunca"` |
| `pausa_maxima` | `0.45` | maior silêncio que fica, em segundos. Use `0.3` para ritmo rápido, `0.7` para fala calma, `99` para não cortar |
| `sons` | `true` | efeitos sonoros discretos. `false` desliga todos |
| `cortes` | `[]` | fala que sai: primeira e última palavra |
| `cortes_tempo` | `[]` | trecho que sai, em segundos do original (tosse, barulho, espera) |
| `recados` | os encontrados | só quando a análise errou onde o recado começa ou termina: `[{"de": 8, "ate": 22}]`. Com `[]`, nenhum sai |
| `correcoes` | `{}` | número da palavra e a grafia certa na legenda |
| `estilo` | guardado | muda cores, nome ou profissão só neste vídeo: `{"principal": "#D7263D"}` |
| `efeitos` | `[]` | a lista de efeitos, em qualquer ordem |

## Como marcar o tempo

- **Pela fala (preferido):** `"de"` e `"ate"` com o número da primeira e da última palavra. O efeito acompanha os cortes sozinho.
- **Pelo relógio:** `"ini"` e `"fim"` em segundos do **original**. Obrigatório em `objeto`, `traco` e `dedos`: copie da lista de gestos da análise.
- **Itens:** `"em"` é o número da palavra em que o item aparece. Sem ele, os itens entram em sequência.

Nenhuma palavra marcada pode estar dentro de um corte.

## Campos de cada efeito

O número entre parênteses é o máximo de letras. Textos curtos ficam maiores na tela.

| `tipo` | Campos |
|---|---|
| `legenda` | nenhum. Usa as próprias palavras |
| `nome` | `nome` (28), `profissao` (44). Sem eles, usa os guardados no estilo |
| `frase` | `texto` (48), `antes` (32, linha pequena acima). Palavra entre `*asteriscos*` fica acesa |
| `lista` | `titulo` (26), `itens`: 2 a 5 com `texto` (24), `detalhe` (32), `icone`, `em` |
| `numero` | `valor`, `antes` (4, como `R$`), `depois` (6, como `%`), `rotulo` (44), `casas`, `de_valor`, `em` |
| `grafico` | `titulo` (28), `unidade` (4), `forma` (`barras` ou `linha`), `itens`: 2 a 7 com `rotulo` (12), `valor` e `em` |
| `medidor` | `valor` de 0 a 100, `rotulo` (40), `em` |
| `comparacao` | `errado` e `certo`, cada um com `titulo` (20) e até 4 `itens` (30); `em_errado`, `em_certo` |
| `capitulo` | `numero`, `total`, `titulo` (26), `subtitulo` (44) |
| `etapas` | `titulo` (34), `itens`: 3 a 6 com `texto` (24), `icone`, `em` |
| `digitando` | `titulo` (30), `texto` (70) |
| `paineis` | `titulo` (34), `itens`: 3 a 6 com `texto` (24), `valor` (9), `icone`, `em` |
| `cta` | `titulo` (26), `itens`: 1 a 4 com `tipo`, `texto` (26), `em` |
| `encerramento` | `texto` (34), `linha` (48) |
| `foto` | `imagem`, `legenda` (44) |
| `seguindo` | `zoom` de 1.1 a 1.8 (padrão 1.35) |
| `rosto`, `malha`, `foco`, `aneis`, `celular` | nenhum |
| `pontos` | `alvo`: `rosto`, `maos` ou `tudo` |
| `objeto` | `imagem` (sem ela, um cubo de luz), `mao`, `troca` |
| `traco`, `dedos` | `mao`: `esquerda` ou `direita`, se houver gesto nas duas |
| `presos` | `itens`: 1 a 4 com `onde`, `texto` (22), `valor` (9), `em` |
| `atras` | `texto` (16) |
| `contorno` | `imagem` de fundo. Sem ela, um cenário na cor da pessoa |

Todos aceitam `"som": false`. Os de painel ao lado aceitam `"lado": "direita"` ou `"esquerda"`; sem isso, a skill escolhe o lado mais livre.

- **`tipo` do `cta`:** `link`, `like`, `inscrever`, `comentar`, `sino`, `compartilhar`, `seguir`, `salvar`.
- **`onde` do `presos`:** `ombro_esquerdo`, `ombro_direito`, `mao_esquerda`, `mao_direita`. É o lado do corpo da pessoa, não o lado da tela.
- **Ícones:** `alvo`, `balao`, `calendario`, `camera`, `carrinho`, `casa`, `check`, `coracao`, `dinheiro`, `doc`, `engrenagem`, `escudo`, `tesoura`, `estrela`, `foguete`, `grafico`, `ideia`, `link`, `lupa`, `microfone`, `pasta`, `peca`, `pessoa`, `pessoas`, `play`, `presente`, `raio`, `relogio`, `sino`, `som`, `tela`, `telefone`, `varinha`, `x`.
- **Imagens:** JPG, PNG ou WEBP. Use o nome do arquivo, se ele estiver ao lado do vídeo, ou o caminho completo.

## O que pode aparecer junto

- **Um destaque por vez.** Todos os efeitos são destaque, menos os três abaixo.
- `legenda` e `nome` ficam na parte de baixo e combinam com um destaque.
- `seguindo` é movimento de câmera e combina com `legenda`, `nome` e efeitos presos ao rosto.
- Animações de tela cheia (`comparacao`, `capitulo`, `etapas`, `digitando`, `paineis`, `foto`, `encerramento`) escondem a pessoa. Use em trechos em que a explicação vale mais que o rosto.
