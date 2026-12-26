# editar-video

Skill gratuita para o Claude Code. Você grava um vídeo falando para a câmera, digita um comando e recebe o vídeo editado, com efeitos encaixados no que você fala.

## [⬇ Baixar a skill (editar-video.zip)](https://github.com/DIHSR/editar-video/releases/latest/download/editar-video.zip)

Use o link acima. O botão verde "Code" baixa os arquivos com outro nome de pasta, e a instalação não funciona direto.

## Do que precisa

- Windows 10 ou 11, com 8 GB de memória. Não funciona em Mac nem Linux.
- [Claude Code](https://code.claude.com/docs/en/overview) instalado. As ferramentas de edição são gratuitas, mas o Claude Code exige um plano pago do Claude ou créditos.
- Espaço no disco e internet para a primeira vez. A skill olha o seu computador e escolhe o modo:

| | Modo leve | Modo completo |
|---|---|---|
| Para quem | sem placa de vídeo NVIDIA | placa NVIDIA de 4 GB ou mais |
| Download | 1,2 GB | 7,3 GB |
| Espaço livre | 5 GB | 18 GB |
| Efeitos | 25 | 28, com troca do fundo |

## Como instalar

1. Baixe o [editar-video.zip](https://github.com/DIHSR/editar-video/releases/latest/download/editar-video.zip), clique nele com o botão direito e escolha **Extrair tudo**.
2. Abra o Explorador de Arquivos, cole `%USERPROFILE%\.claude` na barra de endereço e dê Enter. Se não houver uma pasta chamada `skills` ali dentro, crie.
3. Copie a pasta `editar-video` (a que tem o arquivo `SKILL.md` dentro) para a pasta `skills`.
4. Feche o Claude Code e abra de novo, na pasta onde está o seu vídeo.
5. Digite `/editar-video lista` para ver os efeitos. Na primeira edição, a skill mostra o que falta baixar e só instala depois do seu ok.

## Como usar

```
/editar-video meu-video.mp4
/editar-video meu-video.mp4 só legenda e zoom
/editar-video meu-video.mp4 vertical para Reels
/editar-video quero tudo em roxo com destaque amarelo
```

A skill mostra um plano em português antes de editar. Você aprova, vê uma prévia curta e recebe um arquivo novo ao lado do original, que nunca é alterado.

## O que ela faz

- **Corte:** tira silêncios, erros e frases repetidas.
- **Recado de edição:** durante a gravação, diga "recado de edição", fale a ordem e termine com "fim do recado". O trecho some do vídeo e a ordem é cumprida.
- **Animações:** legenda palavra por palavra, nome, lista, número, gráfico, medidor, certo e errado, capítulo, etapas, texto digitado, painéis em 3D, chamada para ação e encerramento.
- **Efeitos presos a você:** zoom que segue o rosto, pontos de luz, objeto na mão, desenho no ar, números nos dedos, painéis nos ombros e foco.
- **Só no modo completo:** anéis de luz e texto atrás de você, e troca de fundo.
- **Som:** efeitos discretos e volume ajustado.

Veja em [COMO-GRAVAR.txt](COMO-GRAVAR.txt) a luz, o enquadramento e os gestos que ativam os efeitos.

## Limites conhecidos

- No modo completo, um vídeo longo pode levar horas. A estimativa aparece no plano, antes de começar.
- Mãos muito rápidas borram, e o efeito pode falhar em alguns quadros.
- A skill funciona melhor com uma pessoa só na imagem.
- Assista ao vídeo todo antes de publicar.

Os problemas comuns e as soluções estão no [LEIA-ME.txt](LEIA-ME.txt).

## Licença

Uso gratuito, inclusive em trabalhos pagos. **Não é permitido vender a skill**, sozinha ou dentro de curso, pacote ou assinatura. Leia a [licença](LICENSE.txt) e as [licenças das ferramentas](editar-video/assets/licencas/FERRAMENTAS.txt).

Este projeto não é um produto oficial da Anthropic.
